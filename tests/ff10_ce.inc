/* Private .061 CE emulator only. One synchronous owner, integer DLL.
 * This include is injected into a temporary copy of ce_aa_video.c. */
#if defined(I30_DEVICE_BUILD) || defined(I30_VIDEO_WORKER) || !defined(I30_CE_DSP_VIDEO)
#error Invalid FF10 configuration
#endif
#include "ce_minimal.h"

extern CE_HANDLE LoadLibraryW(const CE_WCHAR *);
extern int FreeLibrary(CE_HANDLE);
extern void *GetProcAddressW(CE_HANDLE, const CE_WCHAR *);
extern int32_t InterlockedCompareExchange(volatile int32_t *, int32_t, int32_t);
extern int32_t InterlockedExchange(volatile int32_t *, int32_t);
#define FF10_W(s) ((const CE_WCHAR *)L##s)
#define FF10_LOG(s) OutputDebugStringW(FF10_W("FF10: " s "\r\n"))
typedef int (*FF10Open)(void);
typedef int (*FF10Step)(uint8_t *, int, unsigned *);
typedef int (*FF10Pack)(uint8_t *, unsigned, unsigned);
typedef unsigned (*FF10Close)(void);

static volatile int32_t ff10_busy __attribute__((section(".data"))) = 0;
static CE_HANDLE ff10_module __attribute__((section(".data"))) = 0;
static FF10Step ff10_step __attribute__((section(".data"))) = 0;
static FF10Pack ff10_pack __attribute__((section(".data"))) = 0;
static FF10Close ff10_close __attribute__((section(".data"))) = 0;
static const unsigned *ff10_planes __attribute__((section(".data"))) = 0;

static void ff10_stop(I30Video *video)
{
    if (video->ff10 == 2) {
        int clean = !ff10_close || !ff10_close();
        if (ff10_module && !FreeLibrary(ff10_module))
            clean = 0;
        ff10_module = 0;
        ff10_close = 0;
        ff10_step = 0;
        ff10_pack = 0;
        ff10_planes = 0;
        free(video->ff10_data);
        video->ff10_data = 0;
        InterlockedExchange(&ff10_busy, clean ? 0 : -1);
        if (clean)
            FF10_LOG("closed");
        else
            FF10_LOG("quarantined");
    }
    video->ff10 = 0;
}

static int ff10_start(I30Video *video)
{
    if (InterlockedCompareExchange(&ff10_busy,1,0))
        return 0;
    video->ff10 = 2;
#ifdef OASIS_SMALL_AU19
    video->ff10_capacity = 32768;
    video->ff10_data = malloc(video->ff10_capacity + 64);
#else
    video->ff10_data = malloc(524288 + 64);
#endif
    if (!video->ff10_data)
        return 0;
    ff10_module = LoadLibraryW(FF10_W("\\DiskA\\Application\\NAVI\\i30sf9.dll"));
    if (!ff10_module)
        return 0;
    FF10Open start = (FF10Open)GetProcAddressW(ff10_module,FF10_W("decoder_open"));
    ff10_step = (FF10Step)GetProcAddressW(ff10_module,FF10_W("decoder_step"));
    ff10_pack = (FF10Pack)GetProcAddressW(ff10_module,FF10_W("decoder_pack"));
    FF10Close stop = (FF10Close)GetProcAddressW(ff10_module,FF10_W("decoder_close"));
    if (!start || !ff10_step || !ff10_pack || !stop)
        return 0;
    ff10_close = stop;
    if (start())
        return 0;
    FF10_LOG("opened scalar");
    return 1;
}

static int ff10_copy(uint8_t *dst, const unsigned *p)
{
    if (!dst || !p || p[0] != 800 || p[1] != 480)
        return 0;
    for (unsigned i=0; i<3; ++i) {
        unsigned w = i ? 400 : 800, h = i ? 240 : 480;
        if (!p[2+i] || p[5+i]<w || p[5+i]>4096 || p[2+i]>UINT32_MAX-h*p[5+i])
            return 0;
        for (unsigned y=0; y<h; ++y,dst+=w)
            __builtin_memcpy(dst,(void *)(uintptr_t)(p[2+i]+y*p[5+i]),w);
    }
    return 1;
}

int ff10_present_packet(uint8_t *dst, unsigned bytes)
{
    if (!ff10_planes)
        return 0;
#ifdef FF10_PACKED
    return bytes == 768000 && ff10_pack(dst,bytes,1600);
#else
    return bytes == 576000 && ff10_copy(dst,ff10_planes);
#endif
}

/* A config-only Annex B message may precede the first IDR. Keep its
 * parameter sets together until a complete access unit arrives. */
static int ff10_headers(const uint8_t *p, unsigned n)
{
    unsigned saw_params = 0;
    for (unsigned i=0; i+3<n; ++i) {
        if (p[i] || p[i+1] || p[i+2]!=1)
            continue;
        unsigned type = p[i+3] & 31;
        if (type==7 || type==8)
            saw_params = 1;
        else if (type!=6 && type!=9)
            return 0;
        i += 2;
    }
    return saw_params;
}

static int ff10_decode(I30Video *video, const I30VideoTarget *target, uint8_t *data, unsigned n, int replay)
{
#ifdef OASIS_SMALL_AU19
    if (video->ff10 == 3)
        return -1;
#endif
#ifdef FF10_DSP_FALLBACK
    /* VID1 replays a concatenated GOP. FF10 accepts one AU per call.
     * Only a bounded header-only prefix may be joined to the first AU.
     * Otherwise let h264bsd rebuild all references from the complete GOP. */
    if (video->ff10 == 3)
        return -1;
    if (video->ff10 == 1 && (n > 524288 || (replay &&
        (n > 16384 || !ff10_headers(data,n))))) {
        video->ff10 = 0;
        FF10_LOG("history to h264bsd");
    }
#endif
    if (video->ff10 == 1 && !ff10_start(video)) {
        FF10_LOG("open fallback");
        ff10_stop(video);
    }
    if (video->ff10 != 2)
        return decode_software(video,target,data,n,replay);
    if (!data || !n || n>524288-video->ff10_header)
        return -1;
#ifdef OASIS_SMALL_AU19
    /* Synchronous only. No FFmpeg plane or packet survives a completed
       call. The only persistent input is a config-only Annex B prefix. */
    if (video->ff10_header + n > video->ff10_capacity) {
        unsigned capacity = video->ff10_capacity;
        while (capacity < video->ff10_header + n)
            capacity *= 2;
        uint8_t *grown = malloc(capacity + 64);
        if (!grown) {
            int cold = !video->picture && !video->ff10_header;
            ff10_stop(video);
            if (cold)
                return decode_software(video, target, data, n, replay);
            video->ff10 = 3;
            return -1;
        }
        if (video->ff10_header)
            __builtin_memcpy(grown, video->ff10_data, video->ff10_header);
        free(video->ff10_data);
        video->ff10_data = grown;
        video->ff10_capacity = capacity;
    }
#endif
    uint8_t *au = video->ff10_data;
    __builtin_memcpy(au+video->ff10_header,data,n);
    unsigned size = n + video->ff10_header;
    __builtin_memset(au+size,0,64);
    if (!video->picture && size<=16384 && ff10_headers(data,n)) {
        video->ff10_header = size;
        FF10_LOG("buffered params");
        return 0;
    }
    unsigned planes[8];
#ifdef I30_FIELD_DIAGNOSTICS
    uint32_t started = video->diag ? i30_field_decode_start(video->diag) : 0;
#endif
    int failed = ff10_step(au,size,planes);
#ifdef I30_FIELD_DIAGNOSTICS
    if (video->diag)
        i30_field_decode_end(video->diag, started);
#endif
    if (failed || planes[0]!=800 || planes[1]!=480) {
        /* No decoder switch across unknown reference state. The first
         * complete AU is still available, including any buffered headers. */
        int result = -1;
        if (!video->picture) {
            FF10_LOG("first fallback");
            result = decode_software(video,target,au,size,replay);
        } else {
            FF10_LOG("lost reference");
        }
        ff10_stop(video);
#ifdef FF10_DSP_FALLBACK
        /* Never start a cold h264bsd decoder on a dependent slice. */
        if (result < 0)
            video->ff10 = 3;
#endif
        return result;
    }
    video->ff10_header = 0;
    if (!video->picture)
        FF10_LOG("first 800x480");
    ++video->picture;
    if (replay || !target)
        return 0;

    const I30VideoGeometry g = {800,480,0,0,800,480};
    ff10_planes = planes;
#ifdef FF10_PACKED
    int shown = target->present_uyvy ? target->present_uyvy(target->context,&g,0) : 0;
#else
    int shown = target->present_yuv ? target->present_yuv(target->context,&g,0) : 0;
#endif
    ff10_planes = 0;
    if (shown > 0 && !video->ff10_shown) {
        video->ff10_shown = 1;
#ifdef FF10_PACKED
        FF10_LOG("DD accepted UYVY");
#else
        FF10_LOG("DD accepted I420");
#endif
    }
    if (shown)
        return shown>0;
    if (video->dsp_i420_bytes < 576000) {
        uint8_t *buf = malloc(576000);
        if (!buf)
            return -1;
        free(video->dsp_i420);
        video->dsp_i420 = buf;
        video->dsp_i420_bytes = 576000;
        FF10_LOG("GDI fallback");
    }
    if (!ff10_copy(video->dsp_i420,planes))
        return -1;
    I30VideoTarget fallback = *target;
    fallback.present_yuv = 0;
    return account_picture(video,&fallback,paint_i420(video,&fallback,&g,video->dsp_i420),0);
}
