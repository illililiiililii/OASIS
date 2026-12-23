/* CPU snapshot only. No device mapping, wire callback or screen. */
#include <stdint.h>
#include "../src/ce/ce_aa_video_frame.h"
#define OASIS_FUSION58
#define OASIS_PEER70
typedef struct {
    unsigned revoked;
    I30VideoGeometry *snapshot;
    unsigned format;
} VideoWorker;
static unsigned WaitForSingleObject(unsigned flag, unsigned timeout)
{
    return flag || timeout ? 0 : 258;
}
#include "../src/ce/experiments/snapshot70.h"

int exercise(void)
{
    I30VideoGeometry g = {800,480,0,0,800,480};
    uint8_t *src = (uint8_t *)0x200000;
    VideoWorker w = {0, (I30VideoGeometry *)0x300000, 0};
    uint8_t *out = (uint8_t *)(w.snapshot+1);
    out[768000] = 17;
    src[767999] = 23;
    src[575999] = 45;
    if (packed70(&w,&g,src)!=1 || w.format!=1) return 1;
    src[767999] = 99;
    if (out[767999]!=23 || out[768000]!=17 || w.snapshot->width!=800) return 2;
    if (planar70(&w,&g,src)!=-1) return 3;
    w.format=0;
    w.revoked=1;
    if (packed70(&w,&g,src)!=-1 || out[767999]!=23) return 4;
    w.revoked=0;
    g.left=1;
    if (packed70(&w,&g,src)!=-1 || w.format) return 5;
    g.left=0;
    out[576000]=11;
    out[575999]=0;
    if (planar70(&w,&g,src)!=1 || w.format!=2 || out[575999]!=45 || out[576000]!=11) return 6;
    return 0;
}
