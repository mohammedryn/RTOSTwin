#include "panic_history.h"
#include "panic_crc.h"
#include <stddef.h>
#define COMMIT UINT32_C(0x48535443)
#define MAGIC UINT32_C(0x31545348)
typedef struct { uint32_t commit; uint8_t body[32]; uint32_t crc; } history_slot;
typedef struct { uint32_t commit; uint8_t body[36]; uint32_t crc; } history_meta;
typedef struct { history_meta meta; history_slot slots[RTOSTWIN_RETAIN_HISTORY_CAPACITY]; } history_store;
typedef char history_store_size_check[(sizeof(history_store)==44+40*RTOSTWIN_RETAIN_HISTORY_CAPACITY) ? 1 : -1];
static int armed;
static volatile history_store store __attribute__((section(".noinit.rtostwin_history"),aligned(4),used));
#ifdef RTOSTWIN_HISTORY_TEST_HOOK
void rtostwin_history_test_step(void);
void rtostwin_history_test_corrupt(unsigned offset) {
 volatile uint8_t *p=(volatile uint8_t *)&store;
 if(offset<sizeof(store)) p[offset]^=1;
}
#define STEP() rtostwin_history_test_step()
#else
#define STEP() ((void)0)
#endif
static void order(void) {
#if defined(__arm__) || defined(__thumb__)
 __asm volatile("dmb" ::: "memory");
#elif defined(__GNUC__) || defined(__clang__)
 __asm volatile("" ::: "memory");
#else
#error "platform barrier required"
#endif
}
static void word(volatile uint32_t *p, uint32_t v) { *p=v; STEP(); }
static void byte(volatile uint8_t *p, uint8_t v) { *p=v; STEP(); }
static void put(volatile uint8_t *p, uint32_t v) { unsigned i; for(i=0;i<4;i++) byte(p+i,(uint8_t)(v>>(8*i))); }
static uint32_t get(const volatile uint8_t *p) { return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24; }
/* Fixed 32-bit remainder avoids a division runtime helper in fault context. */
static uint32_t slot_index(uint32_t generation) {
 uint32_t value=generation-1, remainder=0; unsigned bit=32;
 while(bit--) {
  remainder=(remainder<<1) | ((value>>bit)&1u);
  if(remainder>=RTOSTWIN_RETAIN_HISTORY_CAPACITY) remainder-=RTOSTWIN_RETAIN_HISTORY_CAPACITY;
 }
 return remainder;
}
static int meta_valid(void) {
 uint32_t gen=get(store.meta.body+24), count=get(store.meta.body+28);
 return store.meta.commit==COMMIT && get(store.meta.body+32)==MAGIC && count==(gen<RTOSTWIN_RETAIN_HISTORY_CAPACITY ? gen:RTOSTWIN_RETAIN_HISTORY_CAPACITY) &&
   store.meta.crc==rtostwin_panic_crc32(store.meta.body,36);
}
static int event_legal(uint32_t ident, uint32_t arg0, uint32_t arg1, int schema2) {
 int allowed=ident>=0x8000 || (ident>=0x1000 && ident<=0x1002) ||
   (schema2 && (ident==0x1003 || ident==0x1004)) ||
   ident==0x2000 || ident==0x2001 || (ident>=0x3000 && ident<=0x3002) ||
   ident==0x3010 || ident==0x3011 || (ident>=0x4000 && ident<=0x4002);
 return allowed && ((ident!=0x2000 && ident!=0x2001) || (arg0<=65535 && arg1!=0));
}
static int members_valid(uint32_t first, uint32_t count) {
 uint32_t i, previous=0;
 for(i=0;i<count;i++) {
  uint32_t g=first+i; const volatile history_slot *s=&store.slots[slot_index(g)];
  uint32_t seq=get(s->body+16);
  uint32_t flags=(uint32_t)s->body[22] | (uint32_t)s->body[23]<<8;
  int unknown_time=1; unsigned j;
  for(j=0;j<8;j++) if(s->body[8+j]!=255) unknown_time=0;
  uint32_t ident=(uint32_t)s->body[20] | (uint32_t)s->body[21]<<8;
  if(!event_legal(ident,get(s->body+24),get(s->body+28),
                  (RTOSTWIN_COMPILED_CATEGORIES & RTOSTWIN_CATEGORY_SCHEDULER)!=0)) return 0;
  if(s->commit!=COMMIT || get(s->body)!=g || s->crc!=rtostwin_panic_crc32(s->body,32) || (i && seq<=previous) || flags>1 || unknown_time) return 0;
  previous=seq;
 }
 return 1;
}
void rtostwin_history_bind(void) { armed=0; }
rtostwin_status_t rtostwin_history_rearm(const uint8_t id[20], uint32_t fp) {
 unsigned i; int known=0; armed=0; if(!id) return RTOSTWIN_STATUS_INVALID;
 for(i=0;i<20;i++) known |= id[i];
 if(!known) return RTOSTWIN_STATUS_INVALID;
 word(&store.meta.commit,0); order();
 for(i=0;i<20;i++) byte(store.meta.body+i,id[i]);
 put(store.meta.body+20,fp); put(store.meta.body+24,0); put(store.meta.body+28,0); put(store.meta.body+32,MAGIC);
 word(&store.meta.crc,rtostwin_panic_crc32(store.meta.body,36)); order(); word(&store.meta.commit,COMMIT); order();
 armed=1;
 return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_history_publish(const rtostwin_event_t *e, uint32_t epoch) {
 uint32_t gen,count; volatile history_slot *s;
 if(!e || e->timestamp==UINT64_MAX || (e->flags & ~1u) ||
    !event_legal(e->id,e->arg0,e->arg1,(RTOSTWIN_COMPILED_CATEGORIES & RTOSTWIN_CATEGORY_SCHEDULER)!=0)) {
  if(armed) { word(&store.meta.commit,0); order(); armed=0; }
  return RTOSTWIN_STATUS_INVALID;
 }
 if(!armed || !meta_valid()) return RTOSTWIN_STATUS_NOT_READY;
 gen=get(store.meta.body+24); count=get(store.meta.body+28);
 if(count && !members_valid(gen,1)) return RTOSTWIN_STATUS_NOT_READY;
 if(gen==UINT32_MAX || (count && e->sequence<=get(store.slots[slot_index(gen)].body+16))) {
   word(&store.meta.commit,0); order(); return RTOSTWIN_STATUS_FULL;
 }
 word(&store.meta.commit,0); order(); ++gen; s=&store.slots[slot_index(gen)];
 word(&s->commit,0); order(); put(s->body,gen); put(s->body+4,epoch);
 put(s->body+8,(uint32_t)e->timestamp); put(s->body+12,(uint32_t)(e->timestamp>>32));
 put(s->body+16,e->sequence); byte(s->body+20,(uint8_t)e->id); byte(s->body+21,(uint8_t)(e->id>>8));
 byte(s->body+22,(uint8_t)e->flags); byte(s->body+23,(uint8_t)(e->flags>>8)); put(s->body+24,e->arg0); put(s->body+28,e->arg1);
 word(&s->crc,rtostwin_panic_crc32(s->body,32)); order(); word(&s->commit,COMMIT); order();
 put(store.meta.body+24,gen); put(store.meta.body+28,count<RTOSTWIN_RETAIN_HISTORY_CAPACITY ? count+1:RTOSTWIN_RETAIN_HISTORY_CAPACITY);
 word(&store.meta.crc,rtostwin_panic_crc32(store.meta.body,36)); order(); word(&store.meta.commit,COMMIT); order();
 return RTOSTWIN_STATUS_OK;
}
rtostwin_status_t rtostwin_history_read(const uint8_t id[20], uint32_t fp, rtostwin_panic_history_record_t *out, uint32_t capacity, uint32_t *out_count) {
 uint32_t gen,count,i; unsigned j; int known=0;
 if(!id || !out || !out_count) return RTOSTWIN_STATUS_INVALID;
 for(j=0;j<20;j++) { known |= id[j]; if(id[j]!=store.meta.body[j]) return RTOSTWIN_STATUS_CONFIG_MISMATCH; }
 if(!known || get(store.meta.body+20)!=fp) return RTOSTWIN_STATUS_CONFIG_MISMATCH;
 if(!meta_valid()) return RTOSTWIN_STATUS_NOT_READY;
 gen=get(store.meta.body+24); count=get(store.meta.body+28);
 if(count && !members_valid(gen-count+1,count)) return RTOSTWIN_STATUS_NOT_READY;
 if(capacity<count) return RTOSTWIN_STATUS_FULL;
 for(i=0;i<count;i++) {
  uint32_t g=gen-count+1+i; const volatile uint8_t *p=store.slots[slot_index(g)].body; uint64_t t;
  out[i].epoch=get(p+4); out[i].record_schema=(RTOSTWIN_COMPILED_CATEGORIES & RTOSTWIN_CATEGORY_SCHEDULER) ? 2u : 1u;
  t=(uint64_t)get(p+8) | ((uint64_t)get(p+12)<<32);
  out[i].timestamp=t; out[i].sequence=get(p+16);
  out[i].id=(uint16_t)((uint16_t)p[20]|(uint16_t)p[21]<<8);
  out[i].flags=(uint16_t)((uint16_t)p[22]|(uint16_t)p[23]<<8);
  out[i].arg0=get(p+24); out[i].arg1=get(p+28);
 }
 *out_count=count;
 return RTOSTWIN_STATUS_OK;
}
unsigned rtostwin_history_inline(const uint8_t id[20], uint32_t fp, uint32_t epoch, volatile rtostwin_panic_slot_t *out) {
 uint32_t gen,count,first,i; unsigned j;
 if(!armed || !id || !out || !epoch || !meta_valid() || get(store.meta.body+20)!=fp) return 0;
 for(j=0;j<20;j++) if(id[j]!=store.meta.body[j]) return 0;
 gen=get(store.meta.body+24); count=get(store.meta.body+28); if(!count) return 0;
 if(count>4) count=4;
 first=gen-count+1;
 if(!members_valid(first,count)) return 0;
 for(i=0;i<count;i++) {
  const volatile uint8_t *p=store.slots[slot_index(first+i)].body;
  uint32_t ident=(uint32_t)p[20] | (uint32_t)p[21]<<8;
  if(get(p+4)!=epoch || !event_legal(ident,get(p+24),get(p+28),0)) return 0;
 }
 for(i=0;i<count;i++) {
  const volatile uint8_t *p=store.slots[slot_index(first+i)].body;
  for(j=0;j<24;j++) rtostwin_panic_slot_write(out,140+i*24+j,p[8+j]);
 }
 rtostwin_panic_slot_write(out,136,(uint8_t)count);
 return (unsigned)count;
}
