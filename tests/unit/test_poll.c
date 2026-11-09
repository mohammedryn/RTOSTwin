#include <assert.h>
#include <string.h>
#include <rtostwin/rtostwin.h>

static uint32_t lock_depth,tx_calls,time_reads;
static uint64_t now;
static bool complete_inline=true,reenter;
static rtostwin_status_t backend=RTOSTWIN_STATUS_OK;
static uint8_t last[128];
static size_t last_size;

uint32_t rtostwin_port_lock(void) { return lock_depth++; }
void rtostwin_port_unlock(uint32_t saved) { assert(lock_depth==saved+1u); lock_depth=saved; }
uint64_t rtostwin_port_time_now(void) { time_reads++; return now; }
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t size)
{
    assert(lock_depth==0u && size<=sizeof(last));
    tx_calls++; memcpy(last,data,size); last_size=size;
    if(reenter) {
        const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
        rtostwin_poll_result_t nested=rtostwin_poll(1u);
        assert(nested.status==RTOSTWIN_STATUS_BUSY && nested.records_processed==0u && nested.bytes_submitted==0u);
        assert(rtostwin_init(&config)==RTOSTWIN_STATUS_BUSY);
        assert(rtostwin_stop()==RTOSTWIN_STATUS_BUSY);
        assert(rtostwin_start()==RTOSTWIN_STATUS_BUSY);
    }
    if(backend==RTOSTWIN_STATUS_OK && complete_inline) rtostwin_tx_complete(true);
    return backend;
}

static rtostwin_poll_result_t poll(uint16_t budget,uint32_t status,uint16_t records,uint16_t bytes)
{
    rtostwin_poll_result_t result=rtostwin_poll(budget);
    assert(result.status==status && result.records_processed==records && result.bytes_submitted==bytes);
    assert(lock_depth==0u);
    return result;
}

int main(void)
{
    const rtostwin_config_t config=RTOSTWIN_CONFIG_INIT;
    rtostwin_stats_t stats;
    uint8_t saved[128];
    uint32_t calls;
    poll(1u,RTOSTWIN_STATUS_NOT_READY,0u,0u);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    poll(0u,RTOSTWIN_STATUS_OK,0u,0u); assert(tx_calls==0u && time_reads==0u);
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u); assert(last[3]==1u);
    poll(1u,RTOSTWIN_STATUS_OK,0u,102u);
    poll(1u,RTOSTWIN_STATUS_OK,0u,44u);
    calls=tx_calls;
    poll(1u,RTOSTWIN_STATUS_OK,0u,0u); assert(tx_calls==calls);
    /* A backend rejection is distinct from an empty READY queue. */
    assert(rtostwin_record(0x8001u,99u,0u)==RTOSTWIN_STATUS_OK);
    backend=RTOSTWIN_STATUS_NOT_READY;
    calls=tx_calls;
    poll(1u,RTOSTWIN_STATUS_NOT_READY,1u,0u);
    assert(tx_calls==calls+1u && last_size==54u); memcpy(saved,last,last_size);
    poll(1u,RTOSTWIN_STATUS_NOT_READY,0u,0u);
    assert(tx_calls==calls+2u && last_size==54u && memcmp(saved,last,last_size)==0);
    backend=RTOSTWIN_STATUS_OK;
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u);
    assert(tx_calls==calls+3u && last_size==54u && memcmp(saved,last,last_size)==0);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock_discontinuity(1000000u,1u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u);
    poll(1u,RTOSTWIN_STATUS_OK,0u,102u);
    poll(1u,RTOSTWIN_STATUS_OK,0u,44u);
    now=42u;
    assert(rtostwin_record(0x8001u,1u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,2u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,3u,0u)==RTOSTWIN_STATUS_OK);
    poll(2u,RTOSTWIN_STATUS_OK,2u,78u); assert(last[3]==3u);
    poll(1u,RTOSTWIN_STATUS_OK,1u,54u);
    rtostwin_get_stats(&stats); assert(stats.records_sent==3u);
    assert(rtostwin_record(0x8001u,4u,0u)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,5u,0u)==RTOSTWIN_STATUS_OK);
    backend=RTOSTWIN_STATUS_BUSY; complete_inline=false;
    poll(1u,RTOSTWIN_STATUS_BUSY,1u,0u); memcpy(saved,last,last_size);
    poll(1u,RTOSTWIN_STATUS_BUSY,1u,0u); assert(memcmp(saved,last,last_size)==0);
    calls=tx_calls;
    poll(1u,RTOSTWIN_STATUS_BUSY,0u,0u); assert(tx_calls==calls+1u);
    backend=RTOSTWIN_STATUS_OK;
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u); assert(memcmp(saved,last,last_size)==0);
    calls=tx_calls;
    poll(1u,RTOSTWIN_STATUS_BUSY,0u,0u); assert(tx_calls==calls);
    assert(rtostwin_stop()==RTOSTWIN_STATUS_BUSY);
    assert(rtostwin_record(0x8001u,6u,0u)==RTOSTWIN_STATUS_NOT_READY);
    rtostwin_tx_complete(true);
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u); /* Drain READY bytes after stopping. */
    rtostwin_tx_complete(true);
    poll(1u,RTOSTWIN_STATUS_NOT_READY,0u,0u);
    assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
    assert(rtostwin_record(0x8001u,6u,0u)==RTOSTWIN_STATUS_OK);
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u); /* New epoch is announced first. */
    rtostwin_tx_complete(true);
    poll(1u,RTOSTWIN_STATUS_OK,0u,102u);
    rtostwin_tx_complete(true);
    poll(1u,RTOSTWIN_STATUS_OK,0u,44u);
    rtostwin_tx_complete(true);
    poll(1u,RTOSTWIN_STATUS_OK,1u,54u);
    rtostwin_tx_complete(false);
    complete_inline=true; reenter=true;
    poll(1u,RTOSTWIN_STATUS_OK,0u,54u); assert(last[3]==1u);
    reenter=false;
    poll(1u,RTOSTWIN_STATUS_NOT_READY,0u,0u);
    assert(rtostwin_init(&config)==RTOSTWIN_STATUS_OK);
    rtostwin_get_stats(&stats); assert(stats.records_written==0u);
    return 0;
}
