/* One open decoder per run, no display or driver handle. */
#include "sw_decode_core.h"
#include "ce_aa_rgb565.h"
#include "rgb44.h"
#include "convert45.h"
static Tables45 lut;
static U began,mask;
_Static_assert(sizeof(W)==2 && sizeof(u"A")==4 && sizeof(wchar_t)==4,"UTF-16 CE boundary");

static void rgb565(const U *p){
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
static void (*const kernels[])(const U*)={old_yuv,new_yuv,rgb565,new_rgb};
static const char *const labels[]={"uy0","uy1","rgb0","rgb1"};
static const char *const rate[]={"uy0_mfps","uy1_mfps","rgb0_mfps","rgb1_mfps"};

static void budget(void){
    if(GetTickCount()-began>=1800000U || memory().free<16U*1024*1024 ||
       GetFileAttributesW(ROOT u"STOP")!=~0U)fail("stop_budget");
}

static void bench(U ff,U run,U gops){
    U p[8]={0},peak=0,minfree=~0U;
    Q dec=0,cvt[4]={0};
    budget();
    str(ff?"FFMPEG":"H264BSD");key("run",run);sync_log(" OPEN");
    U baseline=mallinfo().uordblks;
    if(ff){
        if(decoder_open())fail("ff_open");
    }else if(h264bsdInit(&decoder43,1)!=H264BSD_RDY)fail("bsd_open");
    U start=GetTickCount(),idle=GetIdleTime();
    Q cpu=thread43();
    for(U frame=0;frame<12*gops;frame++){
        if(frame%12)budget();
        U i=frame%12,n=lengths[i];
        if(!n || n>65536)fail("size");
        memcpy(input,inputs[i],n);memset(input+n,0,64);
        Q t=clock43();
        if(ff){
            if(decoder_step(input,n,p))fail("ff_step");
        }else decode_bsd(n,frame,p);
        Q a=clock43();
        if(a<t || a-t>~(Q)0-dec || p[0]!=800 || p[1]!=480)fail("decode_clock_geometry");
        dec+=a-t;
        for(U k=0;k<3;k++)if(!p[k+2] || p[k+5]<(k?400:800) || p[k+5]>4096)fail("pitch");
        U yuv=~0U,pixel[2]={0};
        Q dt[4]={0};
        for(U k=0;k<3;k++)for(U y=0;y<(k?240:480);y++)
            yuv=crc(yuv,(uint8_t*)p[k+2]+y*p[k+5],k?400:800);
        if(~yuv!=expected_i420[i])fail("i420");
        /* Paired mode rotates all four. Single modes alternate formats. */
        for(U j=0;j<(mask==15?4:2);j++){
            U k=mask==15?(j+frame)&3:(((j+frame)&1)*2+(mask==10));
            Q b=clock43();
            kernels[k](p);
            Q c=clock43();
            if(b<a || c<b || c-b>~(Q)0-cvt[k])fail("counter_order");
            dt[k]=c-b;cvt[k]+=dt[k];
            U actual=~crc(~0U,packed,sizeof(packed));
            pixel[k/2]=actual;
            if(actual!=(k>=2?rgb_crc[i]:expected_uyvy[i])){
                str("MISMATCH");key("i",frame);key("kernel",k);str(" got=");hex32(actual);
                end();fail("pixels");
            }
        }
        if(frame<12){
            str("FRAME");key("i",frame);key("dec",a-t);
            for(U k=0;k<4;k++)if(mask&(1U<<k))key(labels[k],dt[k]);
            str(" i420=");hex32(~yuv);str(" uyvy=");hex32(pixel[0]);
            str(" rgb565=");hex32(pixel[1]);str(" CRC_OK");end();
        }
        U heap=mallinfo().uordblks,freebytes=memory().free;
        if(heap>peak)peak=heap;
        if(freebytes<minfree)minfree=freebytes;
        if(i==11){
            str("GOP");key("frames",frame+1);key("heap",heap);key("free",freebytes);
            key("dec",dec);
            for(U k=0;k<4;k++)if(mask&(1U<<k))key(labels[k],cvt[k]);
            sync_log(" CRC_OK");
            Sleep(10);budget();
        }
    }
    Q done=thread43();
    U elapsed=GetTickCount()-start,delta=GetIdleTime()-idle;
    if(ff)decoder_close();else h264bsdShutdown(&decoder43);
    U remaining=mallinfo().uordblks;
    str(ff?"FFMPEG":"H264BSD");key("run",run);key("frames",12*gops);
    key("dec",dec);key("wall_ms",elapsed);key("idle_ms",delta);
    if(cpu && done>=cpu)key("thread_100ns",done-cpu);else str(" thread=unknown");
    if(!dec || hz>~(Q)0/(12000*gops))fail("timer_resolution");
    Q units=12000*gops*hz;
    key("decode_mfps",units/dec);
    for(U k=0;k<4;k++)if(mask&(1U<<k)){
        if(!cvt[k] || dec>~(Q)0-cvt[k])fail("timer_resolution");
        key(labels[k],cvt[k]);key(rate[k],units/(dec+cvt[k]));
    }
    key("heap_peak_sample",peak);key("heap_before",baseline);key("heap_after",remaining);
    key("arena_peak",brk_peak);key("free_min",minfree);
    if(remaining!=baseline)fail("heap_delta");
    sync_log(" CLOSED");
}
static int marker(const W *path){
    U attrs=GetFileAttributesW(path);
    if(attrs==~0U)return 0;
    if(attrs&0x450)fail("mode_type");
    H h=CreateFileW(path,0x80000000U,1,0,3,0x80,0);
    if(!h || h==BAD)fail("mode_read");
    U high=0,n=GetFileSize(h,&high);
    if(!CloseHandle(h) || n || high)fail("mode_size");
    return 1;
}

int inspect_gate(void){
    began=GetTickCount();
    if(!QueryPerformanceFrequency(&hz) || !hz)fail("frequency");
    int longrun=marker(ROOT u"LONG.RUN"),mid=marker(ROOT u"MID.RUN");
    int base=marker(ROOT u"BASE.RUN"),fast=marker(ROOT u"FAST.RUN");
    if((longrun && mid) || (base && fast))fail("mode");
    mask=base?5:fast?10:15;
    U gops=longrun?150:mid?20:1;
    U runs=2;
    str("SW46 input=" VECTOR_SHA);key("mask",mask);key("hz",hz);key("gops",gops);key("runs",runs);
    str(" display=not_opened");end();
    sync_log("BEFORE_ALLOC");
    if(memory().free<32U*1024*1024)fail("low_ram");
    arena=LocalAlloc(0,LIMIT);
    if(!arena)fail("allocation");
    Q start=clock43();
    if(mask&10)init45(&lut);
    Q finish=clock43();
    if(finish<start)fail("init_clock");
    str("READY");key("lut_bytes",sizeof(lut));key("init_ticks",finish-start);sync_log(" INIT");
    for(U i=0;i<runs;i++)bench(i,i,gops);
    if(LocalFree(arena))fail("release");
    arena=0;
    return 0;
}
