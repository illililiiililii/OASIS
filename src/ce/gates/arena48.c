/* Only in a private virtual .061 Explorer process, outside field kits. */
#include "gate.h"
#include "vectors.h"
extern H LoadLibraryW(const W*);
extern int FreeLibrary(H);
extern void *GetProcAddressW(H,const W*);
static uint8_t packet[65536+64];

static void sample(const char *stage){
    Memory m=memory();
    str(stage);key("free",m.free);key("va",m.free_virt);end();
}

static U checksum(const U *frame){
    if(frame[0]!=800 || frame[1]!=480)fail("dimensions");
    U crc=~0U;
    for(U i=0;i<3;i++){
        U w=i?400:800,h=i?240:480,pitch=frame[5+i];
        const uint8_t *p=(const uint8_t*)frame[2+i];
        if(!p || pitch<w || pitch>4096)fail("stride");
        for(U y=0;y<h;y++)
            for(U x=0;x<w;x++)crc=crc_table[(crc^p[y*pitch+x])&255]^(crc>>8);
    }
    return ~crc;
}

int inspect_gate(void){
    for(U pass=0;pass<2;pass++){
        key("pass",pass);sample(" before");
        sync_log("load");
        H dll=LoadLibraryW(ROOT L"i30sf48.dll");
        if(!dll){key("error",GetLastError());fail("load");}
        int (*open48)(void)=GetProcAddressW(dll,L"decoder_open");
        int (*step)(uint8_t*,int,U*)=GetProcAddressW(dll,L"decoder_step");
        int (*close48)(void)=GetProcAddressW(dll,L"decoder_close");
        if(!open48||!step||!close48)fail("exports");
        sample("loaded");
        sync_log("open");
        int rc=open48();
        if(rc){key("rc",(U)rc);fail("open");}
        sample("opened");
        sync_log("decode");
        for(U i=0;i<12;i++){
            U frame[8]={0},n=lengths[i];
            if(!n || n>65536)fail("input");
            memcpy(packet,inputs[i],n);
            memset(packet+n,0,64);
            U tick=GetTickCount();
            rc=step(packet,n,frame);
            U ms=GetTickCount()-tick;
            if(rc){key("rc",(U)rc);fail("decode");}
            U crc=checksum(frame);
            key("frame",i);key("step_ms",ms);str(" crc=");hex32(crc);end();
            if(crc!=expected_i420[i])fail("crc");
            if(!i || i==11)sample("active");
        }
        sync_log("close");
        if(close48())fail("live heap");
        sample("closed");
        sync_log("unload");
        if(!FreeLibrary(dll))fail("unload");
        sample("released");
        sync_log("cycle OK");
    }
    return 0;
}
