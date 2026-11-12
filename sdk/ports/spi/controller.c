#include <rtostwin/spi.h>
#include <rtostwin/spi_wire.h>
#include <rtostwin/port.h>
#include <rtostwin/rtostwin.h>
#ifndef RTOSTWIN_SPI_TOKEN_MAX
#define RTOSTWIN_SPI_TOKEN_MAX UINT32_MAX
#endif
typedef enum { IDLE, PREP, ASSERT_CS, ARM, SHIFT, RESULT, CANCEL, FINISH } state_t;
static struct {
 rtostwin_spi_config_t cfg;
 rtostwin_spi_segment_t seg[3];
 uint8_t header[2], trailer[2];
 uint32_t token;
 uint64_t last, phase;
 state_t state;
 bool servicing, pending, success, driver_owned, cs, failed, cancel_sent, clock_seen;
} s;
rtostwin_status_t rtostwin_spi_configure(const rtostwin_spi_config_t *c)
{
 uint32_t lock;
 if (!c) return RTOSTWIN_STATUS_INVALID;
 if(c->abi_version!=RTOSTWIN_SPI_ABI_VERSION || c->struct_size<sizeof(*c)) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
 if(!c->signals || !c->chip_select || !c->start || !c->cancel || !c->clock || !c->timeout_ticks) return RTOSTWIN_STATUS_INVALID;
 lock=rtostwin_port_lock();
 if(s.state!=IDLE || s.servicing) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_BUSY; }
 s.cfg=*c; s.clock_seen=false; rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_spi_tx_start(const uint8_t *data,size_t length)
{
 uint32_t lock; uint64_t now; uint16_t crc; bool ready,done,accept,valid;
 if(!data || !length || length>RTOSTWIN_FRAME_BYTES || length>UINT16_MAX) return RTOSTWIN_STATUS_INVALID;
 lock=rtostwin_port_lock();
 if(s.state!=IDLE || s.servicing) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_BUSY; }
 if(!s.cfg.start) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_NOT_READY; }
 if(s.token>=RTOSTWIN_SPI_TOKEN_MAX) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_FULL; }
 s.state=PREP; rtostwin_port_unlock(lock);
 s.cfg.signals(s.cfg.context,&ready,&done,&accept); (void)done; (void)accept;
 valid=s.cfg.clock(s.cfg.context,&now);
 if(valid && s.clock_seen && now<s.last) valid=false;
 if(valid) { s.last=now; s.clock_seen=true; }
 if(!ready || !valid) { lock=rtostwin_port_lock(); s.state=IDLE; rtostwin_port_unlock(lock); return ready ? RTOSTWIN_STATUS_NOT_READY : RTOSTWIN_STATUS_BUSY; }
 s.header[0]=(uint8_t)length; s.header[1]=(uint8_t)(length>>8);
 crc=rtostwin_spi_crc16(0xffffu,s.header,2); crc=rtostwin_spi_crc16(crc,data,(uint16_t)length);
 s.trailer[0]=(uint8_t)crc; s.trailer[1]=(uint8_t)(crc>>8);
 s.seg[0].data=s.header; s.seg[0].length=2; s.seg[1].data=data; s.seg[1].length=(uint16_t)length; s.seg[2].data=s.trailer; s.seg[2].length=2;
 lock=rtostwin_port_lock(); ++s.token; s.last=now; s.phase=now; s.pending=false; s.driver_owned=false; s.cs=false; s.failed=false; s.cancel_sent=false; s.state=ASSERT_CS; rtostwin_port_unlock(lock);
 return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_spi_complete(uint32_t token,bool success)
{
 uint32_t lock=rtostwin_port_lock();
 if(!token || token!=s.token || !s.driver_owned || s.pending) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_INVALID; }
 s.pending=true; s.success=success; rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_spi_service(void)
{
 uint32_t lock; uint64_t now=0; bool valid,expired,ready,done,accept,pending,success; rtostwin_status_t rc;
 lock=rtostwin_port_lock();
 if(s.servicing || s.state==PREP) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_BUSY; }
 if(s.state==IDLE) { rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_NOT_READY; }
 s.servicing=true; rtostwin_port_unlock(lock);
 valid=s.cfg.clock(s.cfg.context,&now); expired=!valid || now<s.last || (now-s.phase)>=s.cfg.timeout_ticks;
 if(valid && now>=s.last) s.last=now;
 if(expired && s.state!=CANCEL && s.state!=FINISH) { s.failed=true; s.state=s.driver_owned ? CANCEL : FINISH; }
 switch(s.state) {
 case ASSERT_CS:
  s.cfg.chip_select(s.cfg.context,true); s.cs=true; s.phase=now; s.state=ARM; break;
 case ARM:
  s.cfg.signals(s.cfg.context,&ready,&done,&accept); (void)accept;
  if(!ready && !done) {
   lock=rtostwin_port_lock(); s.driver_owned=true; s.state=SHIFT; rtostwin_port_unlock(lock);
   rc=s.cfg.start(s.cfg.context,s.seg,s.token);
   lock=rtostwin_port_lock();
   if(rc!=RTOSTWIN_STATUS_OK) { s.failed=true; if(!s.pending) { s.pending=true; s.success=false; } }
   rtostwin_port_unlock(lock); s.phase=now;
  }
  break;
 case SHIFT:
  lock=rtostwin_port_lock(); pending=s.pending; success=s.success; if(pending) s.driver_owned=false; rtostwin_port_unlock(lock);
  if(pending) { s.cfg.chip_select(s.cfg.context,false); s.cs=false; s.phase=now; if(!success || s.failed) { s.failed=true; s.state=FINISH; } else s.state=RESULT; }
  break;
 case RESULT:
  s.cfg.signals(s.cfg.context,&ready,&done,&accept); (void)ready;
  if(done) { s.failed=!accept; s.state=FINISH; }
  break;
 case CANCEL:
  lock=rtostwin_port_lock(); pending=s.pending; if(pending) s.driver_owned=false; rtostwin_port_unlock(lock);
  if(pending) s.state=FINISH;
  else if(!s.cancel_sent) { s.cancel_sent=true; s.cfg.cancel(s.cfg.context,s.token); }
  break;
 case FINISH:
  if(s.cs) { s.cfg.chip_select(s.cfg.context,false); s.cs=false; }
  rtostwin_tx_complete(!s.failed);
  lock=rtostwin_port_lock(); s.state=IDLE; rtostwin_port_unlock(lock); break;
 default: break;
 }
 lock=rtostwin_port_lock(); s.servicing=false; rtostwin_port_unlock(lock); return RTOSTWIN_STATUS_OK;
}
