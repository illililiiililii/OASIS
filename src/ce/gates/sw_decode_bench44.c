/* One open decoder per run, no display or driver handle. */
#include "sw_decode_core.h"
#include "ce_aa_rgb565.h"
#include "rgb44.h"
static U began;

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

static void budget(void){
    if(GetTickCount()-began>=1800000U || memory().free<16U*1024*1024 ||
       GetFileAttributesW(ROOT L"STOP")!=~0U)fail("stop_budget");
}

static void bench(U ff,U run,U gops){
    U p[8]={0},peak=0,minfree=~0U;
    Q dec=0,cvt[2]={0,0};
    budget();
    str(ff?"FFMPEG":"H264BSD");key("run",run);sync_log(" OPEN");
    U baseline=mallinfo().uordblks;
    if(ff){
        if(decoder_open())fail("ff_open");
    }else if(h264bsdInit(&decoder43,1)!=H264BSD_RDY)fail("bsd_open");
    U start=GetTickCount(),idle=GetIdleTime();
    Q cpu=thread43();
    for(U frame=0;frame<12*gops;frame++){
        U i=frame%12,n=lengths[i];
        if(!n || n>65536)fail("size");
        memcpy(input,inputs[i],n);memset(input+n,0,64);
        Q t=clock43();
        if(ff){
            if(decoder_step(input,n,p))fail("ff_step");
        }else decode_bsd(n,frame,p);
        Q a=clock43();
        if(a<t || p[0]!=800 || p[1]!=480)fail("decode_clock_geometry");
        dec+=a-t;
        for(U k=0;k<3;k++)if(!p[k+2] || p[k+5]<(k?400:800) || p[k+5]>4096)fail("pitch");
        U yuv=~0U,out[2];
        Q dt[2];
        for(U k=0;k<3;k++)for(U y=0;y<(k?240:480);y++)
            yuv=crc(yuv,(uint8_t*)p[k+2]+y*p[k+5],k?400:800);
        /* Alternate the first conversion to balance cache effects. */
        for(U j=0;j<2;j++){
            U rgb=(j+frame+frame/12)&1;
            Q b=clock43();
            if(rgb)rgb565(p);else convert(p);
            Q c=clock43();
            if(b<a || c<b)fail("counter_order");
            dt[rgb]=c-b;cvt[rgb]+=c-b;
            out[rgb]=~crc(~0U,packed,sizeof(packed));
        }
        if(frame<12 || ~yuv!=expected_i420[i] || out[0]!=expected_uyvy[i] || out[1]!=rgb_crc[i]){
            str("FRAME");key("i",frame);key("dec",a-t);key("uyvy_ticks",dt[0]);key("rgb_ticks",dt[1]);
            str(" i420=");hex32(~yuv);str(" uyvy=");hex32(out[0]);str(" rgb565=");hex32(out[1]);end();
            if(~yuv!=expected_i420[i] || out[0]!=expected_uyvy[i] || out[1]!=rgb_crc[i])fail("pixels");
        }
        U heap=mallinfo().uordblks,freebytes=memory().free;
        if(heap>peak)peak=heap;
        if(freebytes<minfree)minfree=freebytes;
        if(i==11){
            str("GOP");key("frames",frame+1);key("heap",heap);key("free",freebytes);
            key("dec",dec);key("uyvy",cvt[0]);key("rgb",cvt[1]);sync_log(" CRC_OK");
            Sleep(10);budget();
        }
    }
    Q done=thread43();
    U elapsed=GetTickCount()-start,delta=GetIdleTime()-idle;
    if(ff)decoder_close();else h264bsdShutdown(&decoder43);
    U remaining=mallinfo().uordblks;
    str(ff?"FFMPEG":"H264BSD");key("run",run);key("frames",12*gops);
    key("dec",dec);key("uyvy",cvt[0]);key("rgb",cvt[1]);key("wall_ms",elapsed);key("idle_ms",delta);
    if(cpu && done>=cpu)key("thread_100ns",done-cpu);else str(" thread=unknown");
    if(dec && cvt[0] && cvt[1] && hz<=~(Q)0/(12000*gops) && dec<=~(Q)0-cvt[0] && dec<=~(Q)0-cvt[1]){
        key("decode_mfps",12000*gops*hz/dec);
        key("uyvy_mfps",12000*gops*hz/(dec+cvt[0]));
        key("rgb_mfps",12000*gops*hz/(dec+cvt[1]));
    }else fail("timer_resolution");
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
    int longrun=marker(ROOT L"LONG.RUN"),mid=marker(ROOT L"MID.RUN");
    if(longrun && mid)fail("mode");
    U gops=longrun?150:mid?20:1;
    U runs=gops==1?4:2;
    str("SW44 input=" VECTOR_SHA);key("hz",hz);key("gops",gops);key("runs",runs);
    str(" display=not_opened");end();
    sync_log("BEFORE_ALLOC");
    if(memory().free<32U*1024*1024)fail("low_ram");
    arena=LocalAlloc(0,LIMIT);
    if(!arena)fail("allocation");
    for(U i=0;i<runs;i++)bench(i==1 || i==2,i,gops);
    if(LocalFree(arena))fail("release");
    arena=0;
    return 0;
}
