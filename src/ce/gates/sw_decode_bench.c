#include "sw_decode_core.h"
static void bench(U ff,U pass){
    U p[8]={0},peak=0,minfree=~0U;
    Q dec=0,cvt=0;
    str(ff?"FFMPEG":"H264BSD");key("pass",pass);sync_log(" OPEN");
    U baseline=mallinfo().uordblks;
    if(ff){
        if(decoder_open())fail("ff_open");
    }else if(h264bsdInit(&decoder43,1)!=H264BSD_RDY)fail("bsd_open");
    U start=GetTickCount(),idle=GetIdleTime();
    Q cpu=thread43();
    for(U i=0;i<12;i++){
        U n=lengths[i];
        if(!n || n>65536)fail("size");
        memcpy(input,inputs[i],n);memset(input+n,0,64);
        Q t=clock43();
        if(ff){
            if(decoder_step(input,n,p))fail("ff_step");
        }else decode_bsd(n,i,p);
        Q a=clock43();
        if(p[0]!=800 || p[1]!=480)fail("geometry");
        for(U k=0;k<3;k++)if(!p[k+2] || p[k+5]<(k?400:800) || p[k+5]>4096)fail("pitch");
        Q b=clock43();
        convert(p);
        Q c=clock43();
        if(a<t || b<a || c<b)fail("counter_order");
        dec+=a-t;cvt+=c-b;
        U yuv=~0U;
        for(U k=0;k<3;k++)for(U y=0;y<(k?240:480);y++)
            yuv=crc(yuv,(uint8_t*)p[k+2]+y*p[k+5],k?400:800);
        U out=~crc(~0U,packed,sizeof(packed));
        if(!pass){str("FRAME");key("i",i);key("dec",a-t);key("convert",c-b);
            str(" yuv=");hex32(~yuv);str(" uyvy=");hex32(out);end();}
        if(~yuv!=expected_i420[i] || out!=expected_uyvy[i]){
            str("CRC_ERROR");key("i",i);end();fail("pixels");
        }
        U heap=mallinfo().uordblks,freebytes=memory().free;
        if(heap>peak)peak=heap;
        if(freebytes<minfree)minfree=freebytes;
    }
    Q done=thread43();
    U elapsed=GetTickCount()-start,delta=GetIdleTime()-idle;
    if(ff)decoder_close();else h264bsdShutdown(&decoder43);
    U remaining=mallinfo().uordblks;
    str(ff?"FFMPEG":"H264BSD");key("pass",pass);key("frames",12);
    key("dec",dec);key("convert",cvt);key("wall_ms",elapsed);key("idle_ms",delta);
    if(cpu && done>=cpu)key("thread_100ns",done-cpu);else str(" thread=unknown");
    if(dec && dec<=(~(Q)0-cvt) && hz<=~(Q)0/12000){
        key("decode_mfps",12000*hz/dec);key("combined_mfps",12000*hz/(dec+cvt));
    }
    key("heap_peak_sample",peak);key("heap_before",baseline);key("heap_after",remaining);
    key("arena_peak",brk_peak);key("free_min",minfree);
    sync_log(" CRC_OK");
    if(remaining!=baseline)fail("heap_delta");
}
int inspect_gate(void){
    U start=GetTickCount();
    if(!QueryPerformanceFrequency(&hz) || !hz)fail("frequency");
    U longrun=GetFileAttributesW(ROOT L"LONG.RUN")==0x20;
    U count=longrun?150:2;
    str("SW43 input=" VECTOR_SHA);key("hz",hz);key("pairs",count);key("arena_cap",LIMIT);end();
    sync_log("BEFORE_ALLOC");
    if(memory().free<32U*1024*1024)fail("low_ram");
    arena=LocalAlloc(0,LIMIT);
    if(!arena)fail("allocation");
    for(U i=0;i<count;i++){
        for(U j=0;j<2;j++){
            if(GetTickCount()-start>=1800000U || memory().free<16U*1024*1024 ||
               GetFileAttributesW(ROOT L"STOP")!=~0U)fail("stop_budget");
            bench((i+j)&1,i);
            Sleep(10);
        }
    }
    if(LocalFree(arena))fail("release");
    arena=0;
    return 0;
}
