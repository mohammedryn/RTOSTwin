/* Native fault-context model, not an exception, watchdog or physical reset.
 * Repository-private v2 helpers below demonstrate an application-owned normal
 * export. They are not a new installed SDK transport or automatic poll path. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/panic.h>
#include <rtostwin/port.h>
#include "protocol/v2.h"
#include "case_identity.h"

static bool fault_context;
static uint32_t depth, wire_sequence;
uint64_t rtostwin_port_time_now(void) { assert(!fault_context); return 100u; }
uint32_t rtostwin_port_lock(void) { assert(!fault_context); return depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(!fault_context && depth == saved + 1u); depth = saved; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data, size_t length)
{ (void)data; (void)length; assert(0 && "model does not service a transport"); return RTOSTWIN_STATUS_UNSUPPORTED; }

static void emit(uint8_t type, const uint8_t *payload, uint16_t length)
{
    uint8_t framed[128]; unsigned i;
    uint16_t size;
    assert(!fault_context && depth == 0u);
    size = rtostwin_v2_frame(framed, sizeof(framed), type, 0x5245434fu, wire_sequence++,
                              UINT64_MAX, payload, length);
    assert(size != 0u);
    for (i = 0u; i < size; ++i) printf("%02x", framed[i]);
    puts("");
}

int main(void)
{
    const rtostwin_config_t config = RTOSTWIN_CONFIG_INIT;
    const uint8_t identity[20] = CASE_FIRMWARE_ID;
    uint32_t stacked[8] = {0u, 0u, 0u, 0u, 0u, 0x08001001u, 0x08001235u, 0x01000000u};
    rtostwin_panic_config_t binding = {0};
    rtostwin_fault_input_t input = {0};
    rtostwin_panic_t recovered, untouched;
    rtostwin_panic_history_record_t history[4];
    rtostwin_clock_info_t clock;
    rtostwin_v2_session_t session = {0};
    rtostwin_v2_build_t build = {0};
    uint8_t payload[102], body[60], map[2] = {0u, 0u};
    uint32_t count = 0u; uint16_t size, index;
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u, RTOSTWIN_CLOCK_REASON_FREQUENCY) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_get_clock_info(&clock) == RTOSTWIN_STATUS_OK);
    memcpy(binding.firmware_id, identity, sizeof(identity));
    binding.stack_low = (uintptr_t)stacked; binding.stack_high = (uintptr_t)(stacked + 8);
    binding.core = RTOSTWIN_PANIC_CORE_M0; binding.fault_register_mask = 0x80u;
    assert(rtostwin_panic_configure(&binding) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_panic_history_rearm() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_start() == RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8000u, 7u, 8u) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_stop() == RTOSTWIN_STATUS_OK);
    input.msp = (uintptr_t)stacked; input.exc_return = 0xfffffff9u;
    input.reason = 42u; input.session_id = 0x4641554cu; input.clock_epoch = clock.epoch;
    input.fault_valid_mask = 0x80u; input.fault_registers[7] = 3u;
    /* The known PC and context are modeled inputs. No CPU exception is raised. */
    fault_context = true;
    assert(rtostwin_panic_capture(&input) == RTOSTWIN_STATUS_OK);
    fault_context = false;
    /* Reinitialization exercises normal rebinding, not startup RAM clearing. */
    assert(rtostwin_init(&config) == RTOSTWIN_STATUS_OK);
    memset(&recovered, 0x5a, sizeof(recovered)); untouched = recovered;
    binding.firmware_id[0] ^= 0xffu;
    assert(rtostwin_panic_configure(&binding) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_panic_read(&recovered) == RTOSTWIN_STATUS_CONFIG_MISMATCH);
    assert(memcmp(&recovered, &untouched, sizeof(recovered)) == 0);
    binding.firmware_id[0] ^= 0xffu;
    assert(rtostwin_panic_configure(&binding) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_panic_read(&recovered) == RTOSTWIN_STATUS_OK);
    assert(rtostwin_panic_history_read(history, 4u, &count) == RTOSTWIN_STATUS_OK && count == 1u);
    assert(history[0].epoch == clock.epoch && history[0].id == 0x8000u);

    session.capabilities = 0x109u; /* streaming, panic, known firmware; clock unknown */
    session.categories = 1u; session.record_capacity = RTOSTWIN_RECORD_CAPACITY; session.frame_capacity = 128u;
    size = rtostwin_v2_session(payload, sizeof(payload), &session); assert(size); emit(1u, payload, size);
    memcpy(build.firmware_id, identity, sizeof(identity));
    build.fingerprint = RTOSTWIN_CONFIG_FINGERPRINT; build.word_bytes = 4u; build.endian = 1u;
    assert(rtostwin_v2_build(body, sizeof(body), &build) == sizeof(body));
    size = rtostwin_v2_chunk(payload, sizeof(payload), 1u, 1u, 0u, 1u, 60u, body, 60u); assert(size); emit(2u, payload, size);
    size = rtostwin_v2_chunk(payload, sizeof(payload), 2u, 1u, 0u, 1u, 2u, map, 2u); assert(size); emit(2u, payload, size);
    for (index = 0u; index < 3u; ++index) {
        uint16_t offset = (uint16_t)(index * 86u), bytes = (uint16_t)(256u - offset);
        if (bytes > 86u) bytes = 86u;
        size = rtostwin_v2_chunk(payload, sizeof(payload), 0u, 1u, index, 3u, 256u, recovered.bytes + offset, bytes);
        assert(size); emit(7u, payload, size);
    }
    rtostwin_panic_clear();
    assert(rtostwin_panic_read(&untouched) != RTOSTWIN_STATUS_OK);
    assert(depth == 0u);
    fprintf(stderr, "{\"mismatched_read_rejected\":true,\"rejected_output_unchanged\":true,"
                    "\"clear_rejected_read\":true,\"history_count\":%lu,\"pc\":%lu,\"lr\":%lu,"
                    "\"configuration_fingerprint\":%lu}\n", (unsigned long)count,
                    (unsigned long)stacked[6], (unsigned long)stacked[5], (unsigned long)RTOSTWIN_CONFIG_FINGERPRINT);
    return 0;
}
