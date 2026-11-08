#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "encoder.c"

static void zero_snapshot(full_snapshot_t *snapshot)
{
    memset(snapshot, 0, sizeof(full_snapshot_t));
}

static uint16_t encode_accepted(const full_snapshot_t *snapshot, uint8_t *buffer,
                                uint16_t capacity, bool keyframe)
{
    uint16_t size = encoder_encode(snapshot, buffer, capacity, keyframe);
    if (size > 0u) {
        assert(encoder_commit());
    }
    return size;
}

static void test_keyframe_matches_root_golden_payload(void)
{
    full_snapshot_t snap;
    uint8_t buf[64];
    const uint8_t expected[] = {
        0x34u, 0x12u, 0x04u, 0x03u, 0x02u, 0x01u, 0x01u,
        0x49u, 0x44u, 0x4Cu, 0x45u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u,
        0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u, 0x00u,
        0x00u, 0x00u, 0x20u, 0x00u, 0x64u, 0x00u, 0x00u, 0x00u,
        0x40u, 0x1Fu, 0x00u, 0x00u, 0x00u, 0x1Eu, 0x00u, 0x00u, 0x07u
    };

    encoder_init();
    zero_snapshot(&snap);

    snap.sequence_num = 0x1234u;
    snap.timestamp_ticks = 0x01020304u;
    snap.task_count = 1u;
    memcpy(snap.tasks[0].name, "IDLE", 5u);
    snap.tasks[0].stack_hwm_words = 32u;
    snap.tasks[0].runtime_ticks = 100u;
    snap.memory.heap_free_bytes = 8000u;
    snap.memory.heap_min_ever_bytes = 7680u;
    snap.memory.cpu_utilization_pct = 7u;

    assert(encode_accepted(&snap, buf, (uint16_t)sizeof(buf), true) == (uint16_t)sizeof(expected));
    assert(encoder_last_was_keyframe() == true);
    assert(memcmp(buf, expected, sizeof(expected)) == 0);
}

static void test_delta_memory_tags(void)
{
    full_snapshot_t snap;
    uint8_t buf[64];

    encoder_init();
    zero_snapshot(&snap);
    assert(encode_accepted(&snap, buf, (uint16_t)sizeof(buf), true) == 16u);

    snap.memory.heap_free_bytes = 0x12345678u;
    assert(encode_accepted(&snap, buf, (uint16_t)sizeof(buf), false) == 5u);
    assert(encoder_last_was_keyframe() == false);
    assert(buf[0] == (uint8_t)(WF_DELTA_SYSTEM_TAG_BASE | WF_DELTA_FIELD_HEAP_FREE));
    assert(buf[1] == 0x78u);
    assert(buf[4] == 0x12u);
}

static void test_task_topology_change_forces_keyframe(void)
{
    full_snapshot_t snap;
    uint8_t buf[128];

    encoder_init();
    zero_snapshot(&snap);
    snap.task_count = 1u;
    memcpy(snap.tasks[0].name, "IDLE", 5u);
    assert(encode_accepted(&snap, buf, (uint16_t)sizeof(buf), true) == 40u);

    snap.task_count = 2u;
    memcpy(snap.tasks[1].name, "COMM", 5u);
    assert(encode_accepted(&snap, buf, (uint16_t)sizeof(buf), false) == 64u);
    assert(encoder_last_was_keyframe() == true);
}

static void test_v1_rejects_16_delta_tasks(void)
{
    full_snapshot_t snap;
    uint8_t buf[512];
    encoder_init();
    zero_snapshot(&snap);
    snap.task_count = 16u;
    assert(encoder_encode(&snap, buf, sizeof(buf), true) == 0u);
}

static void test_unaccepted_first_frame_does_not_commit_baseline(void)
{
    full_snapshot_t snap;
    uint8_t buf[64];
    encoder_init();
    zero_snapshot(&snap);
    snap.memory.heap_free_bytes = 100u;
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 16u);
    /* The queue refused this candidate: no history may be committed. */
    snap.memory.heap_free_bytes = 50u;
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 16u);
    assert(encoder_last_was_keyframe());
}

static void test_busy_does_not_commit_baseline(void)
{
    full_snapshot_t snap;
    uint8_t buf[64];
    encoder_init();
    zero_snapshot(&snap);
    snap.memory.heap_free_bytes = 100u;
    assert(encode_accepted(&snap, buf, sizeof(buf), false) == 16u);
    snap.memory.heap_free_bytes = 50u;
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 5u);
    /* BUSY: retry the same changed field against the accepted 100-byte state. */
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 5u);
    assert(buf[0] == 0xf5u && buf[1] == 50u);
    assert(encoder_commit());
    assert(!encoder_commit());
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 0u);
    assert(!encoder_commit());
    snap.memory.heap_free_bytes = 25u;
    assert(encoder_encode(&snap, buf, 1u, false) == 0u);
    assert(!encoder_commit());
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 5u);
    assert(buf[1] == 25u);
}

static void test_same_name_new_task_generation_forces_keyframe(void)
{
    full_snapshot_t snap;
    uint8_t buf[64];
    encoder_init();
    zero_snapshot(&snap);
    snap.task_count = 1u;
    memcpy(snap.tasks[0].name, "WORK", 5u);
    snap.tasks[0].identity = 0x1234u;
    snap.tasks[0].generation = 1u;
    assert(encode_accepted(&snap, buf, sizeof(buf), false) == 40u);
    snap.tasks[0].generation = 2u;
    assert(encoder_encode(&snap, buf, sizeof(buf), false) == 40u);
    assert(encoder_last_was_keyframe());
}

int main(void)
{
    printf("--- Running Encoder Unit Tests ---\n\n");

    test_keyframe_matches_root_golden_payload();
    printf("  [PASS] Golden keyframe payload\n");

    test_delta_memory_tags();
    printf("  [PASS] Delta memory tags\n");

    test_task_topology_change_forces_keyframe();
    test_v1_rejects_16_delta_tasks();
    test_unaccepted_first_frame_does_not_commit_baseline();
    test_busy_does_not_commit_baseline();
    test_same_name_new_task_generation_forces_keyframe();
    printf("  [PASS] Topology change forces keyframe\n");

    printf("\nALL ENCODER TESTS PASSED\n");
    return 0;
}
