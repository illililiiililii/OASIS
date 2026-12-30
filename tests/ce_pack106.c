#include <stdint.h>
#include "../src/ce/ce_aa_video_frame.h"
#define OASIS_FUSION58
#define OASIS_PEER70
#define OASIS_PACK106
#define OASIS_PLANE89
#define OASIS_PC_SW88
#define OASIS_SPLIT70
typedef struct I30Video { unsigned mode; } I30Video;
typedef struct {
    unsigned revoked;
    I30VideoGeometry *snapshot;
    unsigned format, pending, prefer_packed;
    I30Video *decoder;
} VideoWorker;
static unsigned fail,allocations,packed,copies;
static VideoWorker w;
static unsigned WaitForSingleObject(unsigned flag,unsigned timeout) { return flag || timeout ? 0 : 258; }
static void *LocalAlloc(unsigned flags,unsigned bytes) {
    if (flags || bytes!=576000 || allocations || fail==1) return 0;
    allocations++;
    return (void *)0x200000;
}
static void *LocalFree(void *p) {
    if (p!=(void*)0x200000 || allocations!=1) return p;
    allocations--;
    if (fail==2) w.revoked=1;
    return 0;
}
#include "../src/ce/experiments/snapshot70.h"

int ff10_present_packet(uint8_t *dst,unsigned bytes) {
    copies++;
    if (bytes!=576000 || fail==5) return 0;
    dst[0]=34;
    dst[575999]=71;
    return 1;
}
int ff10_uy92(I30Video *v,uint8_t *out) {
    packed++;
    if (v!=w.decoder || fail==4 || fail==5) return 0;
    if (fail==3) w.revoked=1;
    for (unsigned i=0;i<96000;i++) {
        unsigned at=4*i+1600*(i/400);
        out[at]=out[at+1600]=(uint8_t)(i*3);
        out[at+2]=out[at+1602]=(uint8_t)(i*7+9);
        out[at+1]=(uint8_t)i;
        out[at+3]=(uint8_t)~i;
        out[at+1601]=(uint8_t)(i+7);
        out[at+1603]=(uint8_t)(i-24);
    }
    return 1;
}
int exercise(void) {
    I30Video decoder={0};
    I30VideoGeometry g={800,480,0,0,800,480};
    w.snapshot=(I30VideoGeometry*)0x300000;
    w.prefer_packed=1;
    w.decoder=&decoder;
    uint8_t *d=(uint8_t*)(w.snapshot+1);
    d[768000]=97;
    *(uint8_t*)0x28ca00=19;
    w.revoked=1;
    if (planar70(&w,&g,0)!=-1 || packed || copies) return 1;
    w.revoked=0;
    if (packed70(&w,&g,d)!=-1 || packed || copies) return 2;
    if (planar70(&w,&g,0)!=1 || packed!=1 || copies || w.format!=1 || d[768000]!=97) return 3;
    w.pending=1;
    if (restore106(&w)) return 4;
    w.pending=0;
    w.revoked=1;
    if (restore106(&w)) return 5;
    w.revoked=0;
    w.snapshot->width--;
    if (restore106(&w)) return 6;
    w.snapshot->width++;
    fail=1;
    if (restore106(&w)) return 7;
    fail=0;
    d[1600]^=1;
    if (restore106(&w) || allocations) return 8;
    d[1600]^=1;
    if (!restore106(&w) || w.format!=2 || allocations || restore106(&w)) return 9;
    for (unsigned i=0;i<96000;i++) {
        unsigned at=2*i+800*(i/400);
        if (d[384000+i]!=(uint8_t)(i*3) || d[480000+i]!=(uint8_t)(i*7+9) ||
            d[at]!=(uint8_t)i || d[at+1]!=(uint8_t)~i ||
            d[at+800]!=(uint8_t)(i+7) || d[at+801]!=(uint8_t)(i-24)) return 10;
    }
    if (d[768000]!=97 || *(uint8_t*)0x28ca00!=19) return 11;
    w.format=0;
    fail=2;
    if (planar70(&w,&g,0)!=1 || restore106(&w) || !w.revoked || allocations) return 12;
    w.format=w.revoked=0;
    fail=3;
    if (planar70(&w,&g,0)!=-1 || !w.revoked || w.format || copies) return 13;
    w.revoked=0;
    fail=4;
    if (planar70(&w,&g,0)!=1 || w.format!=2 || copies!=1 || d[0]!=34 || d[575999]!=71) return 14;
    w.format=0;
    fail=5;
    if (planar70(&w,&g,0)!=-1 || w.format!=3 || copies!=2) return 15;
    w.format=w.prefer_packed=fail=0;
    if (planar70(&w,&g,0)!=1 || w.format!=2 || copies!=3 || packed!=5) return 16;
    return 0;
}
