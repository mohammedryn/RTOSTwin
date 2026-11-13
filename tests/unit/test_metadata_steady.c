#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>
#include "protocol/metadata.h"
#include "core/transfer.h"
#include "recording/ring.h"
#include "fakes/fake_port.h"

static unsigned peeks, sequences, contexts;
static bool append_after_peek;
static rtostwin_status_t counted_peek(uint16_t offset, rtostwin_event_t *out, uint32_t *epoch)
{
    rtostwin_status_t result=rtostwin_ring_peek_epoch(offset,out,epoch);
    ++peeks;
    if(append_after_peek) {
        append_after_peek=false;
        assert(rtostwin_record_isr(0x8002u,22u,33u)==RTOSTWIN_STATUS_OK);
    }
    return result;
}
static bool counted_sequence(uint32_t *out);
static void counted_context(uint32_t epoch, rtostwin_clock_info_t *out);
/* Observe real ring reads without adding instrumentation to the SDK. */
#define rtostwin_ring_peek_epoch counted_peek
#define rtostwin_recorder_last_sequence counted_sequence
#define rtostwin_clock_context counted_context
#include "protocol/metadata.c"
#undef rtostwin_ring_peek_epoch
#undef rtostwin_recorder_last_sequence
#undef rtostwin_clock_context
extern bool rtostwin_recorder_last_sequence(uint32_t *out);
static bool counted_sequence(uint32_t *out)
{ ++sequences; return rtostwin_recorder_last_sequence(out); }
extern void rtostwin_clock_context(uint32_t epoch, rtostwin_clock_info_t *out);
static void counted_context(uint32_t epoch, rtostwin_clock_info_t *out)
{ ++contexts; rtostwin_clock_context(epoch,out); }

static uint32_t get32(const uint8_t *p)
{ return p[0]|((uint32_t)p[1]<<8u)|((uint32_t)p[2]<<16u)|((uint32_t)p[3]<<24u); }

static void send_frame(uint16_t limit, uint8_t type, uint16_t expected)
{
    rtostwin_poll_result_t result=rtostwin_poll(limit);
    assert(result.status==RTOSTWIN_STATUS_OK && result.records_processed==expected);
    assert(fake_tx_data[3]==type);
    rtostwin_tx_complete(true);
}

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    fake_port_reset();
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    send_frame(2u,1u,0u); send_frame(2u,2u,0u); send_frame(2u,2u,0u);

    assert(rtostwin_record(0x8001u,11u,44u)==RTOSTWIN_STATUS_OK);
    peeks=sequences=contexts=0u; append_after_peek=true;
    send_frame(2u,3u,2u);
    /* One copy for each record, including an ISR append after head selection. */
    assert(peeks==2u && sequences==0u);
    assert(contexts==0u); /* Current epoch already has a coherent clock snapshot. */
    assert(get32(fake_tx_data+36u)==0u && get32(fake_tx_data+44u)==11u);
    assert(get32(fake_tx_data+60u)==1u && get32(fake_tx_data+68u)==22u);

    for(unsigned i=0u;i<RTOSTWIN_RECORD_CAPACITY;i++)
        assert(rtostwin_record(0x8001u,i,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_FULL);
    send_frame(2u,5u,0u);
    assert(get32(fake_tx_data+28u)==1u && get32(fake_tx_data+44u)==RTOSTWIN_RECORD_CAPACITY+2u);
    /* More loss is sampled but must not starve events or corrupt their head. */
    assert(rtostwin_record(0x8001u,0u,0u)==RTOSTWIN_STATUS_FULL);
    send_frame(2u,3u,2u);
    assert(get32(fake_tx_data+36u)==2u && get32(fake_tx_data+44u)==0u);
    assert(get32(fake_tx_data+60u)==3u && get32(fake_tx_data+68u)==1u);
    assert(rtostwin_ring_count()==RTOSTWIN_RECORD_CAPACITY-2u);
    /* A queued old epoch still needs its historical frequency after a change. */
    contexts=0u;
    assert(rtostwin_clock_discontinuity(2000000u,2u)==RTOSTWIN_STATUS_OK);
    send_frame(2u,1u,0u);
    assert(contexts==1u && get32(fake_tx_data+32u)==1000000u);
    return 0;
}
