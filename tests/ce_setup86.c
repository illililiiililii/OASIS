/* .061 ARM harness. No ROM calls, no real device. */
#define exercise original_checks
#include "ce_notify65.c"
#undef exercise

static union { uint32_t align; uint8_t buf[44]; } slot;
static uint8_t *pending;
static const UsbRequest *setup;
static unsigned allocs,frees,fail,last_code,last_size,submit_error,reject_free;
static uint8_t caller[36];
CE_HANDLE LocalAlloc(uint32_t flags,uint32_t size) {
    ++allocs;
    if(flags || size>sizeof(slot.buf)) ++bad;
    return fail ? 0 : slot.buf;
}
CE_HANDLE LocalFree(CE_HANDLE h) {
    if(h!=slot.buf) ++bad;
    ++frees;
    if(reject_free)return h;
    for(unsigned i=0;i<sizeof(slot.buf);i++)slot.buf[i]=0xed;
    return 0;
}
static CE_HANDLE vendor86(CE_HANDLE d,UsbNotify notify,void *arg,uint32_t flags,
                           const UsbRequest *u,void *buf,uint32_t phy) {
    ++submissions;
    pending=buf;
    setup=u;
    last_code=u->request;
    length=last_size=u->length;
    if(notify || arg || !(flags&USB_NO_WAIT)) ++bad;
    if(submit_error)return 0;
    if(last_code==51){
        if(!(flags&USB_IN) || length!=2 || u->request_type!=0xc0)++bad;
        if(mode!=NO_SIGNAL){pending[0]=2;pending[1]=0;}
    }else if(last_code==52){
        if(u->index!=3 || length!=36 || pending[35]!=0x52 || u->request_type!=0x40)++bad;
    }else if(last_code!=53 || length || buf)++bad;
    return (CE_HANDLE)4;
}
static CE_HANDLE version86(CE_HANDLE p,UsbNotify cb,void *arg,uint32_t flags,
                            uint32_t size,void *buf,uint32_t phy){
    ++submissions;
    length=size;
    pending=buf;
    if(cb || arg || size!=16 || pending[0]!=2 || pending[15]!=15)++bad;
    return (CE_HANDLE)4;
}
static int complete86(CE_HANDLE h){return mode!=NO_SIGNAL;}
static const UsbFunctions api86={.complete=complete86,.status=status,.close_transfer=release,
                                 .vendor_transfer=vendor86,.bulk_transfer=version86};
#define SETUP_LINK { .api=&api86,.stage=USB_STAGE_VERSION,.stop=(CE_HANDLE)3,.timeout=20 }

int exercise(void){
    UsbLink l=SETUP_LINK;
    mode=NO_SIGNAL;
    caller[0]=0xaa;
    caller[1]=0xbb;
    if(control(&l,0,51,0,caller,2) || !pending) return 1;
    pending[0]=0x51; /* late simulated IN even though CloseTransfer returned success */
    if(caller[0]!=0xaa)return 2;
#ifdef OASIS_SETUP86
    if((void *)setup!=slot.buf || pending!=slot.buf+8 || frees || !l.retained86 || submissions!=1)return 3;
    if(control(&l,0,51,0,caller,2) || write_link(&l,caller,16)>=0 || submissions!=1)return 4;
    /* New fixture only after ending the old mock transfer. */
    l=(UsbLink)SETUP_LINK;
    elapsed=0;
    fail=1;
    mode=EARLY;
    if(control(&l,0,51,0,caller,2) || write_link(&l,caller,16)>=0 || submissions!=1)return 5;
    fail=0;
    if(!control(&l,0,51,0,caller,2) || caller[0]!=2 || caller[1]!=0 || frees!=1)return 6;
    caller[35]=0x52;
    if(!control(&l,0,52,3,caller,36) || caller[35]!=0x52 || frees!=2)return 7;
    if(!control(&l,0,53,0,0,0) || last_code!=53 || last_size || frees!=3)return 8;
    caller[15]=15;
    if(write_link(&l,caller,16)!=16 || frees!=4 || caller[15]!=15)return 9;
    submit_error=1;
    if(control(&l,0,51,0,caller,2) || frees!=5 || l.retained86)return 10;
    submit_error=0;
    mode=FAILED_CLOSE;
    caller[0]=0xab;
    if(control(&l,0,51,0,caller,2) || frees!=5 || caller[0]!=0xab || !l.retained86)return 11;
    l=(UsbLink)SETUP_LINK;
    caller[0]=2;
    mode=NO_SIGNAL;
    if(write_link(&l,caller,16)!=-1 || frees!=5 || !l.retained86 || pending!=slot.buf)return 12;
    l=(UsbLink)SETUP_LINK;
    elapsed=0;
    mode=TOO_LONG;
    if(control(&l,0,51,0,caller,2) || frees!=6 || l.retained86 || caller[0]!=2)return 13;
    unsigned before=allocs;
    mode=EARLY;
    if(control(&l,0,52,3,caller,37) || control(&l,0,51,0,0,2) ||
       write_link(&l,caller,17)>=0 || write_link(&l,0,4)>=0 || allocs!=before)return 15;
    reject_free=1;
    if(control(&l,0,51,0,caller,2) || frees!=7)return 16;
    /* Each scenario starts a fresh mock. Never free in-flight memory. */
    l=(UsbLink)SETUP_LINK;
    reject_free=0;
    mode=DRIVER_ERROR;
    caller[0]=3;
    if(control(&l,0,51,0,caller,2) || frees!=8 || l.retained86 || caller[0]!=3)return 17;
    mode=FAILED_CLOSE;
    if(control(&l,0,53,0,0,0) || frees!=8 || !l.retained86 || (void *)setup!=slot.buf)return 18;
#endif
    return bad ? 14 : 0;
}
