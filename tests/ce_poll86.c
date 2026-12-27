/* ARM PC: simulate a delayed polled IN after cancellation, never touch a real bus. */
#define exercise original_checks
#include "ce_notify65.c"
#undef exercise
static uint8_t owned[512], out86[1024];
static uint8_t *submitted;
static unsigned frees,allocs,fail;
CE_HANDLE LocalAlloc(uint32_t flags, uint32_t bytes) {
    if (flags || bytes!=512) ++bad;
    ++allocs;
    return fail ? 0 : owned;
}
CE_HANDLE LocalFree(CE_HANDLE ptr) {
    if (ptr!=owned) ++bad;
    ++frees;
    return 0;
}
static CE_HANDLE receive86(CE_HANDLE pipe,UsbNotify cb,void *arg,uint32_t flags,
                        uint32_t bytes,void *buf,uint32_t phy) {
    if (arg || cb || !(flags&USB_IN) || !(flags&USB_NO_WAIT)) ++bad;
    ++submissions;
    length=bytes;
    submitted=buf;
    for (unsigned i=0;i<bytes;i++) submitted[i]=(uint8_t)(i+submissions);
    return (CE_HANDLE)4;
}
static int complete86(CE_HANDLE t) { return mode!=NO_SIGNAL; }
static int close86(CE_HANDLE t) { ++closes; return mode!=FAILED_CLOSE && mode!=NO_SIGNAL; }

static const UsbFunctions api86={.complete=complete86,.status=status,
                                 .close_transfer=close86,.bulk_transfer=receive86};

int exercise(void) {
#ifdef POLL86_NOTIFY
    int code = original_checks();
    return code ? code : allocs || frees ? 90 : 0;
#endif
    for (unsigned i=0;i<2;i++) {
        UsbLink link={.api=&api86,.stage=i?USB_STAGE_VIDEO:USB_STAGE_VERSION,
                      .stop=(CE_HANDLE)3,.read_size=i?512:I30_VERSION_FRAME_MIN,.timeout=20};
        mode=NO_SIGNAL;
        elapsed=0;
        submitted=0;
        if(read_link(&link,out86,4)!=-1 || !submitted || closes!=submissions) return 1;
        link.staged[0]=0x77;
        submitted[0]=0x33; /* Simulated late completion after failed close. */
        if(link.staged[0]!=0x77) return 2;
#ifdef OASIS_POLL86
        if(submitted!=owned || link.rx86 || !link.retained86 || frees) return 3;
        unsigned n=submissions;
        if(read_link(&link,out86,4)!=-1 || submissions!=n) return 4;
        release86(&link);
        if(frees) return 5;
#endif
    }
#ifdef OASIS_POLL86
    UsbLink link={.api=&api86,.stage=USB_STAGE_VIDEO,.read_size=512,
                  .stop=(CE_HANDLE)3,.timeout=20,.batch=batch};
    mode=EARLY;
    elapsed=0;
    unsigned n=submissions;
    fail=1;
    if(read_pcm(&link,out86,4)!=-1 || n!=submissions || link.rx86) return 6;
    fail=0;
    unsigned a=allocs;
    for(unsigned i=0;i<16;i++) {
        if (read_pcm(&link,out86,4)!=4 || submitted!=owned ||
            read_pcm(&link,out86+4,508)!=508 || link.next_in || link.borrowed83) return 7;
        for(unsigned j=0;j<512;j++) if(out86[j]!=(uint8_t)(submissions+j))return 8;
        if (read_pcm(&link,out86,1024)!=1024 || submitted!=batch) return 9;
        for(unsigned j=0;j<1024;j++) if(out86[j]!=(uint8_t)(submissions+j))return 10;
    }
    if(allocs!=a+1 || submissions!=n+32 || closes!=submissions) return 11;
    mode=FAILED_CLOSE;
    if(read_pcm(&link,out86,1024)!=-1 || !link.retained86 || link.batch) return 12;
    release86(&link);
    release86(&link);
    if(frees!=1 || link.rx86) return 13;
#endif
    return bad ? 14 : 0;
}
