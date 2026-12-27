/* Local standalone .061 scalar LC decode measurement. No device, speaker or display. */
#include "gate.h"
#include "vectors86.h"
extern int start50(const unsigned char *,unsigned);
extern int step50(const unsigned char *,unsigned,unsigned,int16_t *);
extern unsigned stop50(void),used50(void);
extern int release86(void *,unsigned,void *);
extern int QueryPerformanceCounter(Q*),QueryPerformanceFrequency(Q*);

static struct { U before; int16_t pcm[2048]; U after; } output86;
_Static_assert(sizeof(W)==2 && sizeof(u"A")==4 && sizeof(wchar_t)==4,"UTF16 boundary");
static U crc(void) {
    const unsigned char *p=(const unsigned char*)output86.pcm;
    U v=~0u;
    for (U i=0;i<sizeof(output86.pcm);++i) {
        v^=p[i];
        for (U bit=0;bit<8;bit++) v=(v>>1)^(0xedb88320u & (0u-(v&1u)));
    }
    return ~v;
}

int inspect_gate(void) {
    static const unsigned char asc[]={0x11,0x90};
    Q hz=0;
    if (!QueryPerformanceFrequency(&hz) || !hz || hz>1000000000) fail("clock");
    if (memory().free<(16u<<20)) fail("ram");
    str("AAC86 scalar fixed 48000 stereo"); key("hz",hz); key("frames",COUNT86);
    key("bytes",sizeof(vector86)); key("free",memory().free); end();
    U began=GetTickCount();
    for (U mode=0;mode<2;mode++) {
        Q total=0,worst=0,a,b;
        U peak=0,min_free=memory().free,over=0;
        if (GetFileAttributesW(ROOT WSTR("STOP"))!=~0U || GetLastError()!=2) fail("stop");
        sync_log(mode?"BEFORE_ADTS":"BEFORE_RAW");
        if (start50(asc,sizeof(asc))!=0) fail("start");
        output86.before=0x60ead736u; output86.after=0x3bcd21afu;
        for (U i=0;i<COUNT86;i++) {
            U trim=mode?0:7;
            if (GetTickCount()-began>60000 || ((i&15)==0 &&
                (memory().free<(8u<<20) || GetFileAttributesW(ROOT WSTR("STOP"))!=~0U ||
                 GetLastError()!=2))) fail("budget");
            if (sizes86[i]<=7 || sizes86[i]>1543 || offsets86[i]>sizeof(vector86)-sizes86[i]
                || !(vector86[offsets86[i]+1]&1)) fail("bounds");
            if (!QueryPerformanceCounter(&a)) fail("counter");
            int n=step50(vector86+offsets86[i]+trim,sizes86[i]-trim,mode,output86.pcm);
            if (!QueryPerformanceCounter(&b) || b<a || b-a>hz*60) fail("counter");
            if (n!=4096 || output86.before!=0x60ead736u || output86.after!=0x3bcd21afu ||
                crc()!=crc86[i]) fail("pcm");
            total+=b-a;
            if (b-a>worst) worst=b-a;
            if ((b-a)*48000>hz*1024) ++over;
            U heap=used50();
            if (heap>peak) peak=heap;
            if ((i&7)==7) {
                U free=memory().free;
                if (free<min_free) min_free=free;
            }
        }
        if (stop50() || !total) fail("release");
        str(mode?"ADTS":"RAW"); key("ticks",total); key("worst",worst); key("over",over);
        key("heap_peak",peak); key("free_min",min_free); str(" PCM_OK"); end();
        sync_log("STOP_OK");
    }
    if (!release86(0,0,0)) fail("arena");
    sync_log("RELEASE_OK");
    return 0;
}
