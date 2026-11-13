#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "protocol/v2.h"

static const uint64_t timestamp = UINT64_C(0x0102030405060708);

static uint16_t reference_crc(const uint8_t *data, size_t length)
{
    uint16_t crc = 0xffffu;
    for (size_t i = 0; i < length; ++i) {
        crc ^= (uint16_t)((uint16_t)data[i] << 8);
        for (unsigned bit = 0; bit < 8; ++bit)
            crc = (uint16_t)((crc & 0x8000u) ? ((uint32_t)crc << 1) ^ 0x1021u : (uint32_t)crc << 1);
    }
    return crc;
}

static void check_crc_inputs(void)
{
    uint8_t data[257];
    /* Every two-byte input, then all lengths across frame/chunk boundaries. */
    for (unsigned value = 0; value < 65536u; ++value) {
        data[0] = (uint8_t)value; data[1] = (uint8_t)(value >> 8);
        assert(rtostwin_v2_crc16(data, 2) == reference_crc(data, 2));
    }
    for (unsigned i = 0; i < sizeof(data); ++i) data[i] = (uint8_t)(i * 73u + 19u);
    for (size_t length = 0; length <= sizeof(data); ++length)
        assert(rtostwin_v2_crc16(data, length) == reference_crc(data, length));
    /* Exercise every two-byte state prefix through a full block and each tail,
     * at an unaligned address. No input byte may be modified. */
    {
        uint8_t guarded[10]={0x5au,0u,0u,0x91u,0xe7u,0x32u,0x6du,0xc4u,0x18u,0xa5u};
        uint8_t original[10];
        for(unsigned value=0u;value<65536u;value++) {
            guarded[1]=(uint8_t)value; guarded[2]=(uint8_t)(value>>8u);
            memcpy(original,guarded,sizeof(original));
            for(size_t length=4u;length<=8u;length++)
                assert(rtostwin_v2_crc16(guarded+1u,length)==reference_crc(guarded+1u,length));
            assert(memcmp(original,guarded,sizeof(original))==0);
        }
        assert(guarded[0]==0x5au && guarded[3]==0x91u && guarded[8]==0x18u && guarded[9]==0xa5u);
    }
    assert(rtostwin_v2_crc16(NULL,0u)==0xffffu);
}

static unsigned nibble(char c)
{
    if (c >= '0' && c <= '9') return (unsigned)(c - '0');
    if (c >= 'a' && c <= 'f') return (unsigned)(c - 'a') + 10u;
    assert(0); return 0u;
}

static uint16_t payload(const char *name, uint8_t *out)
{
    unsigned i;
    if (strcmp(name, "session") == 0) {
        const rtostwin_v2_session_t session = {0x711u,3u,1000000u,1u,1u,16u,128u,7u};
        return rtostwin_v2_session(out,512u,&session);
    }
    if (strcmp(name, "four_events") == 0) {
        rtostwin_event_t events[4];
        for (i=0u;i<4u;i++) {
            events[i].timestamp=timestamp+i;
            events[i].sequence=UINT32_C(0xfffffffe)+i;
            events[i].id=(uint16_t)(0x8000u+i); events[i].flags=(uint16_t)(i&1u);
            events[i].arg0=UINT32_C(0x10203040)+i; events[i].arg1=UINT32_C(0xa0b0c0d0)+i;
        }
        return rtostwin_v2_events(out,512u,events,4u);
    }
    if (strcmp(name, "loss") == 0) {
        const rtostwin_v2_loss_t loss = {1u,2u,3u,4u,5u,UINT32_MAX};
        return rtostwin_v2_loss(out,512u,&loss);
    }
    if (strcmp(name, "metadata_build") == 0) {
        rtostwin_v2_build_t build;
        uint8_t body[60];
        for (i=0u;i<20u;i++) build.firmware_id[i]=(uint8_t)(i+1u);
        for (i=0u;i<32u;i++) build.sdk_id[i]=(uint8_t)(0xa0u+i);
        build.fingerprint=UINT32_C(0x12345678); build.word_bytes=4u; build.endian=1u;
        assert(rtostwin_v2_build(body,sizeof(body),&build)==60u);
        return rtostwin_v2_chunk(out,512u,1u,1u,0u,1u,60u,body,60u);
    }
    return 0u;
}

int main(int argc, char **argv)
{
    uint8_t out[512], data[512];
    rtostwin_event_t event = {1u,0u,0x8000u,0u,2u,3u};
    uint16_t length;
    unsigned i;
    check_crc_inputs();
    assert(rtostwin_v2_crc16((const uint8_t *)"123456789",9u)==0x29b1u);
    {
        const rtostwin_event_t transitions[2] = {{10u,0u,0x1003u,0u,7u,2u},{20u,1u,0x1004u,0u,7u,2u}};
        static const uint8_t expected[] = {
            2,0,2,0,10,0,0,0,0,0,0,0,0,0,0,0,3,16,0,0,7,0,0,0,2,0,0,0,
            20,0,0,0,0,0,0,0,1,0,0,0,4,16,0,0,7,0,0,0,2,0,0,0};
        assert(rtostwin_v2_events(out,sizeof(out),transitions,2u)==0u);
        assert(rtostwin_v2_events_schema(out,sizeof(out),transitions,2u,2u)==sizeof(expected));
        assert(memcmp(out,expected,sizeof(expected))==0);
        assert(rtostwin_v2_events_schema(out,sizeof(out),transitions,2u,1u)==0u);
        {
            rtostwin_v2_build_t build = {{0},{0},0u,4u,1u};
            assert(rtostwin_v2_build_schema(out,sizeof(out),&build,2u)==60u);
            assert(out[58] == 2u && out[59] == 0u);
            assert(rtostwin_v2_build_schema(out,sizeof(out),&build,3u)==0u);
        }
    }
    assert(rtostwin_v2_frame(NULL,512u,1u,0u,0u,0u,data,1u)==0u);
    assert(rtostwin_v2_frame(out,512u,0u,0u,0u,0u,data,1u)==0u);
    assert(rtostwin_v2_frame(out,512u,8u,0u,0u,0u,data,1u)==0u);
    assert(rtostwin_v2_frame(out,512u,1u,0u,0u,0u,NULL,1u)==0u);
    assert(rtostwin_v2_frame(out,25u,1u,0u,0u,0u,NULL,0u)==0u);
    assert(rtostwin_v2_frame(out,512u,1u,0u,0u,0u,data,65535u)==0u);
    assert(rtostwin_v2_events(out,27u,&event,1u)==0u);
    assert(rtostwin_v2_events(out,28u,&event,1u)==28u);
    assert(rtostwin_v2_events(out,512u,&event,0u)==0u);
    event.flags=2u; assert(rtostwin_v2_events(out,512u,&event,1u)==0u);
    event.flags=0u; event.id=1u; assert(rtostwin_v2_events(out,512u,&event,1u)==0u);
    event.id=0x8000u; event.timestamp=UINT64_MAX;
    assert(rtostwin_v2_events(out,512u,&event,1u)==0u);
    assert(rtostwin_v2_chunk(out,512u,1u,1u,1u,1u,1u,data,1u)==0u);
    assert(rtostwin_v2_chunk(out,512u,1u,0u,0u,1u,1u,data,1u)==0u);
    assert(rtostwin_v2_chunk(out,16u,1u,1u,0u,1u,1u,data,1u)==0u);
    {
        rtostwin_v2_session_t session={1u,0u,0u,0u,1u,16u,54u,0u};
        uint8_t guarded[56];
        assert(rtostwin_v2_session(out,28u,&session)==28u);
        session.capabilities=0x401u;
        assert(rtostwin_v2_session(out,28u,&session)==0u);
        session.epoch=1u; session.frequency_hz=1000u; session.resolution_ticks=1u;
        assert(rtostwin_v2_session(out,27u,&session)==0u);
        assert(rtostwin_v2_session(out,28u,&session)==28u);
        memset(guarded,0x5a,sizeof(guarded));
        assert(rtostwin_v2_frame(guarded+1u,54u,1u,1u,1u,0u,out,28u)==54u);
        assert(guarded[0]==0x5au && guarded[55]==0x5au);
        assert(rtostwin_v2_frame(guarded+1u,53u,1u,1u,1u,0u,out,28u)==0u);
    }
    {
        uint8_t guarded[514];
        uint32_t random=UINT32_C(0x5a1733);
        for(i=0u;i<1000u;i++) {
            size_t capacity,n;
            random=random*UINT32_C(1664525)+UINT32_C(1013904223);
            capacity=(random>>16u)%513u;
            random=random*UINT32_C(1664525)+UINT32_C(1013904223);
            n=(random>>16u)%513u;
            memset(guarded,0x5a,sizeof(guarded)); memset(data,0xaau,sizeof(data));
            length=rtostwin_v2_frame(guarded+1u,capacity,3u,1u,1u,0u,data,n);
            assert(length==((capacity>=26u && n<=capacity-26u) ? n+26u : 0u));
            assert(guarded[0]==0x5au && guarded[capacity+1u]==0x5au);
            if(length==0u) assert(guarded[1]==0x5au);
        }
    }
    if (argc == 2) {
        length=payload(argv[1],out); assert(length>0u);
    } else if (argc == 5 && strcmp(argv[1],"frame")==0) {
        size_t n=strlen(argv[3]); assert((n&1u)==0u && n/2u<=sizeof(data));
        for (i=0u;i<n/2u;i++) data[i]=(uint8_t)((nibble(argv[3][2u*i])<<4u)|nibble(argv[3][2u*i+1u]));
        length=rtostwin_v2_frame(out,sizeof(out),(uint8_t)strtoul(argv[2],NULL,10),
            UINT32_C(0x11223344),(uint32_t)strtoul(argv[4],NULL,10),timestamp,data,n/2u);
        assert(length>0u);
    } else {
        puts("v2 protocol passed"); return 0;
    }
    for(i=0u;i<length;i++) printf("%02x",out[i]);
    puts(""); return 0;
}
