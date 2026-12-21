/* One open decoder per run, no display or driver handle. */
#include "sw_decode_core.h"
#include "ce_aa_rgb565.h"
#include "rgb44.h"
#include "convert45.h"
static Tables45 lut;

static __attribute__((noinline)) void rgb565(const U *p){
    uint16_t *dst=(uint16_t*)packed;
    for(U y=0;y<480;y++){
        const uint8_t *l=(const uint8_t*)p[2]+y*p[5];
        const uint8_t *u=(const uint8_t*)p[3]+(y/2)*p[6];
        const uint8_t *v=(const uint8_t*)p[4]+(y/2)*p[7];
        for(U x=0;x<800;x++)
            *dst++=i30_yuv_pixel_rgb565(l[x]-16,u[x/2]-128,v[x/2]-128);
    }
}


/* Same decoded frame for both implementations. One output buffer. */
static __attribute__((noinline)) void old_yuv(const U *p){convert(p);}
static __attribute__((noinline)) void new_yuv(const U *p){
    uyvy45(800,480,(const uint8_t*)p[2],(const uint8_t*)p[3],(const uint8_t*)p[4],
           p[5],p[6],p[7],(uint32_t*)packed);
}
static __attribute__((noinline)) void new_rgb(const U *p){
    rgb45(800,480,(const uint8_t*)p[2],(const uint8_t*)p[3],(const uint8_t*)p[4],
          p[5],p[6],p[7],(uint32_t*)packed,&lut);
}
int inspect_gate(void){
    if(!QueryPerformanceFrequency(&hz) || !hz || memory().free<32U*1024*1024)fail("preflight");
    str("PAIR45 input=" VECTOR_SHA);key("hz",hz);sync_log(" BEGIN");
    arena=LocalAlloc(0,LIMIT);
    if(!arena)fail("allocation");
    Q t=clock43();
    init45(&lut);
    key("init",clock43()-t);sync_log(" READY");
    void (*const kernels[])(const U*)={old_yuv,new_yuv,rgb565,new_rgb};
    for(U ff=0;ff<2;ff++){
        U p[8]={0};
        if(ff?decoder_open():h264bsdInit(&decoder43,1)!=H264BSD_RDY)fail("open");
        for(U i=0;i<12;i++){
            if(memory().free<16U*1024*1024 || GetFileAttributesW(ROOT L"STOP")!=~0U)fail("stop");
            U n=lengths[i];
            if(!n || n>65536)fail("size");
            memcpy(input,inputs[i],n);memset(input+n,0,64);
            if(ff){
                if(decoder_step(input,n,p))fail("ff_step");
            }else decode_bsd(n,i,p);
            if(p[0]!=800 || p[1]!=480)fail("dimensions");
            for(U j=0;j<3;j++)if(!p[2+j] || p[5+j]<(j?400:800) || p[5+j]>4096)fail("pitch");
            Q dt[4];
            for(U j=0;j<4;j++){
                U k=(j+i)&3;
                Q start=clock43();
                kernels[k](p);
                Q finish=clock43();
                if(finish<=start)fail("clock");
                dt[k]=finish-start;
                if(~crc(~0U,packed,sizeof(packed))!=(k>=2?rgb_crc[i]:expected_uyvy[i]))fail("crc");
            }
            str("PAIR");key("ff",ff);key("i",i);key("uy0",dt[0]);key("uy1",dt[1]);
            key("rgb0",dt[2]);key("rgb1",dt[3]);sync_log(" CRC_OK");
        }
        if(ff)decoder_close();else h264bsdShutdown(&decoder43);
        if(mallinfo().uordblks)fail("heap");
    }
    if(LocalFree(arena))fail("release");
    return 0;
}
