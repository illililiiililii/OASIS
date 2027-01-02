/* ARM test of the scalar PC adapter with simulated return states. No device I/O. */
#include <stdlib.h>
static void release_history94(void *);
#define free release_history94
#include "../src/ce/experiments/ce_dsp_video.c"
#undef free
static unsigned fault,clean,freed,handles,software_calls,released,bad;
static uint8_t history94[]={11,22}, current94[]={33,44};
static void release_history94(void *p){
    if(p==history94)++released;
    else if(p)++bad;
}
void OutputDebugStringW(const CE_WCHAR *s){(void)s;}
int DeviceIoControl(CE_HANDLE h,uint32_t cmd,void *data,uint32_t size,void *status,
                    uint32_t n,uint32_t *count,void *ov){
    if(h!=(CE_HANDLE)1 || n!=4 || count || ov)++bad;
    if(cmd==VID_CLEANUP && size==sizeof(VidRequest)){
        ++clean;
        if(fault==2)++((VidRequest*)data)->slot;
        return fault!=1;
    }
    if(cmd==VID_FREE && size==sizeof(VidMemory)){
        ++freed;
        if(!clean || ((VidMemory*)data)->va!=(freed==1?2:1))++bad;
        return fault!=3;
    }
    ++bad;
    return 0;
}
int CloseHandle(CE_HANDLE h){
    ++handles;
    if(freed!=2 || (uintptr_t)h!=handles)++bad;
    return fault!=4;
}
static int sw(void *ctx,uint8_t *bytes,unsigned size,int show){
    ++software_calls;
    I30DspVideo *v=ctx;
    if(!v->software_only || size!=2 || !clean || (software_calls==1 ?
       (show || bytes!=history94 || released) : (!show || bytes!=current94 || !released)))++bad;
    if(fault==5 && software_calls==1)return -1;
    return show;
}
int exercise(void){
    for(fault=0;fault<=5;fault++){
        I30DspVideo v={0};
        clean=freed=handles=software_calls=released=bad=0;
        v.active=1;
        v.device=(CE_HANDLE)1;
        v.claim=(CE_HANDLE)2;
        v.request.codec=CODEC_H264;
        v.request.width=v.request.surface_width=v.geometry.coded_w=800;
        v.request.height=v.request.surface_height=v.geometry.coded_h=480;
        v.request.pitch=1600;
        v.input.va=1;v.output.va=2;
        v.history=history94;
        v.history_size=v.history_capacity=2;
        int r=fallback(&v,&v,sw,current94,2,I30_DSP_DECODE_FAILED);
        if(r!=(fault==5?-1:1) || software_calls!=(fault==5?1:2) || !v.software_only ||
           released!=1 || v.history || v.history_size || v.history_capacity || bad)return 1+fault;
        stop(&v);
        if(clean!=1 || freed!=((fault==1 || fault==2)?0:fault==3?1:2) ||
           handles!=(fault==4?1:(fault==0 || fault==5)?2:0))return 10+fault;
        if((fault>0 && fault<5)!=!!v.quarantined || !!v.claim!=!!v.quarantined)return 20+fault;
    }
    return 0;
}
