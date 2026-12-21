/* Scalar PC candidate only. Planes expire at the next decoder call. */
#ifndef OASIS_VIDEO47_H
#define OASIS_VIDEO47_H
#define OASIS_RGB47_FLAT
#include "../gates/convert45.h"
#undef OASIS_RGB47_FLAT
enum { PARAM47=16384, PACKET47=512*1024, PAD47=64 };
#ifdef OASIS_DEV49
_Static_assert((unsigned)PACKET47 == (unsigned)I30_SCALAR_PACKET_LIMIT, "video pool and decoder disagree");
#endif
typedef struct {
    const uint8_t *plane[3];
    unsigned stride[3];
} Frame47;
typedef struct {
    Tables45 table;
    Frame47 frame;
    void *module;
    int (*step)(uint8_t*,int,unsigned*);
    int (*close)(void);
    uint8_t *scratch;
#ifndef OASIS_DEV48
    uint8_t *packed;
#endif
    unsigned capacity, config, wait_idr, skipped, errors, using_bsd;
#ifdef OASIS_DEV48
    unsigned need_sync;
#endif
    uint8_t params[PARAM47];
} Scalar47;

static int planes47(Frame47 *f,const unsigned p[8]){
    Frame47 frame={0};
    *f=frame;
    if(p[0]!=800 || p[1]!=480)return 0;
    for(unsigned i=0;i<3;i++){
        unsigned stride=p[5+i],w=i?400:800,h=i?240:480;
        if(!p[2+i] || stride<w || stride>4096 || p[2+i]>UINT32_MAX-h*stride)return 0;
        frame.plane[i]=(const uint8_t*)(uintptr_t)p[2+i];
        frame.stride[i]=stride;
    }
    *f=frame;
    return 1;
}

/* Consumer owns the aligned destination. No decoder pointers leave this call. */
static int convert47(const Frame47 *f,const Tables45 *table,unsigned w,unsigned h,
                     uint8_t *dst,unsigned bytes,int uyvy){
    if(!w || !h || w>800 || h>480 || (w|h)&1 || !dst || ((uintptr_t)dst&3) ||
       bytes<2*w*h || (!uyvy && !table))return 0;
    for(unsigned i=0;i<3;i++)
        if(!f->plane[i] || f->stride[i]<(i?w/2:w) || f->stride[i]>4096)return 0;
    if(uyvy)
        uyvy45(w,h,f->plane[0],f->plane[1],f->plane[2],f->stride[0],f->stride[1],f->stride[2],(uint32_t*)dst);
    else
        rgb45(w,h,f->plane[0],f->plane[1],f->plane[2],f->stride[0],f->stride[1],f->stride[2],(uint32_t*)dst,table);
    return 1;
}

enum { SPS47=1,PPS47=2,IDR47=4,PRED47=8,OTHER47=16 };
/* Inspect Annex B boundaries before feeding either decoder. Never touch
 * encrypted bytes or AAP ordering. Entropy/parameter validation stays in codec. */
static unsigned units47(const uint8_t *p,unsigned n){
    unsigned flags=0,start=0,zeros=0;
    for(unsigned i=0;i<n;i++){
        if(!p[i]){zeros++;continue;}
        if(zeros>=2 && p[i]==1){
            if(i+2>=n || (flags && i-zeros<=start+1))return 0;
            start=++i;
            if(p[i]&128)return 0;
            switch(p[i]&31){
            case 7:flags|=SPS47;break;
            case 8:flags|=PPS47;break;
            case 5:flags|=IDR47;break;
            case 1:flags|=PRED47;break;
            case 6:case 9:case 10:case 11:case 12:flags|=OTHER47;break;
            default:return 0;
            }
        }else if(!flags)return 0;
        zeros=0;
    }
    if(n-zeros<=start+1 || (flags&12)==12)return 0;
    return flags;
}
#endif
