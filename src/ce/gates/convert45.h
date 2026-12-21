/* Opt-in conversion experiment. Even dimensions, valid planar I420 strides,
 * naturally aligned tightly packed output, little-endian ARM. No MMIO. */
#ifndef CONVERT45_H
#define CONVERT45_H
#include <stdint.h>

typedef struct {
    uint16_t r[1024],g[1024],b[1024];
} Tables45;

static void init45(Tables45 *t){
    /* BT.601 fixed-point extrema over 8-bit input are within [-277,534]. */
    for(int i=0;i<1024;i++){
        unsigned v=i<320?0:(i>575?255:i-320);
        t->r[i]=(v>>3)<<11;
        t->g[i]=(v>>2)<<5;
        t->b[i]=v>>3;
    }
}

static inline unsigned pixel45(const Tables45 *t,int y,int r,int g,int b){
    int c=y*298;
    return t->r[(c+r)>>8] | t->g[(c+g)>>8] | t->b[(c+b)>>8];
}

#ifdef OASIS_RGB47_FLAT
__attribute__((noinline, optimize("O2")))
#endif
static void rgb45(unsigned width,unsigned height,const uint8_t *y,const uint8_t *u,
                  const uint8_t *v,unsigned sy,unsigned su,unsigned sv,
                  uint32_t *out,const Tables45 *t){
    const int bias=320*256+128-16*298;
    for(unsigned j=0;j<height;j+=2){
        for(unsigned i=0;i<width;i+=2){
            int d=u[i/2]-128,e=v[i/2]-128;
            int r=bias+409*e,g=bias-100*d-208*e,b=bias+516*d;
#ifdef OASIS_RGB47_FLAT
            /* Both rows use one chroma sample. Four equal lumas are
             * exactly one colour, including at the clipping boundaries. */
            if(y[i]==y[i+1] && y[i]==y[sy+i] && y[i]==y[sy+i+1]){
                uint32_t pixel=pixel45(t,y[i],r,g,b);
                uint32_t pair=pixel | (pixel<<16);
                out[i/2]=pair;
                out[(width+i)/2]=pair;
                continue;
            }
#endif
            out[i/2]=pixel45(t,y[i],r,g,b) | pixel45(t,y[i+1],r,g,b)<<16;
            out[(width+i)/2]=pixel45(t,y[sy+i],r,g,b) | pixel45(t,y[sy+i+1],r,g,b)<<16;
        }
        y+=2*sy;u+=su;v+=sv;out+=width;
    }
}

static void uyvy45(unsigned width,unsigned height,const uint8_t *y,const uint8_t *u,
                   const uint8_t *v,unsigned sy,unsigned su,unsigned sv,uint32_t *out){
    for(unsigned j=0;j<height;j+=2){
        for(unsigned i=0;i<width;i+=2){
            unsigned uv=(unsigned)u[i/2] | (unsigned)v[i/2]<<16;
            out[i/2]=uv | (unsigned)y[i]<<8 | (unsigned)y[i+1]<<24;
            out[(width+i)/2]=uv | (unsigned)y[sy+i]<<8 | (unsigned)y[sy+i+1]<<24;
        }
        y+=2*sy;u+=su;v+=sv;out+=width;
    }
}
#endif
