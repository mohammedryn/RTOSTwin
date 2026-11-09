#include "internal.h"
#include "transfer.h"
#include "protocol/metadata.h"

rtostwin_poll_result_t rtostwin_poll(uint16_t max_records)
{
    rtostwin_poll_result_t result={0u,0u,RTOSTWIN_STATUS_OK};
    rtostwin_status_t prepared, sent;
    uint16_t queued_bytes;
    bool attempted;
    result.status=rtostwin_core_service_enter();
    if(result.status!=RTOSTWIN_STATUS_OK) return result;
    if(max_records!=0u) {
        prepared=rtostwin_protocol_prepare(max_records,&result.records_processed,&queued_bytes);
        sent=rtostwin_transfer_send_bytes(&result.bytes_submitted,&attempted);
        result.status=!attempted && sent==RTOSTWIN_STATUS_NOT_READY ? prepared : sent;
        if(!attempted && result.status==RTOSTWIN_STATUS_NOT_READY && rtostwin_core_running())
            result.status=RTOSTWIN_STATUS_OK; /* An initialized idle stream. */
    }
    rtostwin_core_service_leave();
    return result;
}
