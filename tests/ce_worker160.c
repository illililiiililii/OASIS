/* Exercise the real post-decode consumer on an already decoded I420 frame. */
#define I30_DEVICE_BUILD 1
#define I30_VIDEO_WORKER 1
#define I30_RUNTIME_ACCELERATION 1
#include "ce_aa_video.c"

#define SOURCE160 ((u8 *)0x100080)
#define DEST160 ((void *)0x200080)
#define VIDEO160 ((I30Video *)0x400000)
static volatile unsigned *const log160 = (volatile unsigned *)0x500000;
static volatile unsigned mode;
u32 h264bsdPicWidth(storage_t *s) { return 50; }
u32 h264bsdPicHeight(storage_t *s) { return 30; }
void h264bsdCroppingParams(storage_t *s, u32 *crop, u32 *x, u32 *w, u32 *y, u32 *h)
{
    *crop = mode == 3;
    *x = *y = 0;
    *w = 801;
    *h = 480;
}
u8 *h264bsdNextOutputPicture(storage_t *s, u32 *id, u32 *key, u32 *errors)
{
    ++log160[0];
    *id = *key = *errors = 0;
    return mode == 4 ? 0 : SOURCE160;
}
CE_HANDLE GetProcessHeap(void) { return (CE_HANDLE)1; }
void *HeapAlloc(CE_HANDLE heap, uint32_t flags, uint32_t size)
{
    log160[1] += size;
    return (size == 1536000 && mode != 5) ? DEST160 : 0;
}
int HeapFree(CE_HANDLE heap, uint32_t flags, void *p)
{
    ++log160[7];
    return 1;
}
#ifdef I30_WORKER_VIDEO_LEASE
static int valid(void *worker)
{
    ++log160[2];
    return worker == VIDEO160 && mode != 1;
}
#endif
static CE_HANDLE begin(void *worker)
{
    ++log160[3];
    return (mode == 1 || mode == 2) ? 0 : worker;
}
static void end(void *worker, CE_HANDLE dc)
{
    ++log160[5];
    if (worker != dc) ++log160[7];
}
int StretchDIBits(CE_HANDLE dc, int dx, int dy, int dw, int dh, int sx, int sy, int sw, int sh,
                  const void *data, const BitmapHeader *info, unsigned which, uint32_t raster)
{
    ++log160[4];
    if (dc != VIDEO160 || data != DEST160 || dx || dy || sx || sy || dw != 800 || dh != 480 ||
        sw != 800 || sh != 480 || info->bits != 32 || info->height != -480 || which ||
        raster != I30_SRCCOPY) ++log160[7];
    return 480;
}
int probe(unsigned test)
{
    mode = test;
    VIDEO160->bgra_frame = NULL;
    VIDEO160->bgra_capacity = 0;
    const I30VideoTarget target = { .context=VIDEO160, .begin=begin, .end=end,
#ifdef I30_WORKER_VIDEO_LEASE
                                   .valid=valid,
#endif
    };
    int shown = paint(VIDEO160, mode == 6 ? NULL : &target, 0);
    log160[6] = VIDEO160->bgra_capacity;
    return shown;
}
