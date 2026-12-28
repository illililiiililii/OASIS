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

#ifdef OASIS_PLANE89
static unsigned called89, fail89;
int ff10_present_packet(uint8_t *dst, unsigned n)
{
    called89++;
    if (fail89 || n!=576000U) return 0;
    dst[0]=13;
    dst[n-1]=29;
    return 1;
}
#endif

int exercise(void)
{
    I30VideoGeometry g = {800,480,0,0,800,480};
    uint8_t *src = (uint8_t *)0x200000;
    VideoWorker w = {0, (I30VideoGeometry *)0x300000, 0};
    uint8_t *out = (uint8_t *)(w.snapshot+1);
#ifdef OASIS_PLANE89
    out[576000]=97;
    if (packed70(&w,&g,src)!=-1 || w.format) return 11;
    w.revoked=1;
    if (planar70(&w,&g,0)!=-1 || w.format || called89) return 12;
    w.revoked=0;
    g.top=1;
    if (planar70(&w,&g,0)!=-1 || w.format || called89) return 13;
    g.top=0;
    if (planar70(&w,&g,0)!=1 || w.format!=2 || called89!=1 || out[0]!=13 ||
        out[575999]!=29 || out[576000]!=97 || w.snapshot->height!=480) return 14;
    if (planar70(&w,&g,0)!=-1 || called89!=1) return 15;
    w.format=0;
    fail89=1;
    if (planar70(&w,&g,0)!=-1 || w.format!=3 || called89!=2) return 16;
    w.format=0;
    src[575999]=54;
    if (planar70(&w,&g,src)!=1 || w.format!=2 || called89!=2 ||
        out[575999]!=54 || out[576000]!=97) return 17;
#else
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
#endif
    return 0;
}
