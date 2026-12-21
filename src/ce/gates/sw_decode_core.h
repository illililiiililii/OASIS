/* Private offline benchmark. Both codecs receive the same bounded baseline GOP.
 * No surface, audio or phone. Decoder owns output until the next call. */
#include "gate.h"
#include <malloc.h>
#include "h264bsd_decoder.h"
#include "vectors.h"
extern int decoder_open(void), decoder_step(uint8_t*,int,U*);
extern U decoder_close(void);
extern int GetThreadTimes(H,Q*,Q*,Q*,Q*);
extern int QueryPerformanceCounter(Q*), QueryPerformanceFrequency(Q*);
extern U GetIdleTime(void);
static storage_t decoder43;
static uint8_t input[65536+64],packed[800*480*2] __attribute__((aligned(4)));
static uint8_t *arena;
static U brk_used,brk_peak;
enum { LIMIT=8*1024*1024 };
void *_sbrk(ptrdiff_t count){
    if(!arena || count>(ptrdiff_t)(LIMIT-brk_used) || count< -(ptrdiff_t)brk_used) return (void*)-1;
    void *p=arena+brk_used;
    brk_used+=count;
    if(brk_used>brk_peak)brk_peak=brk_used;
    return p;
}
static Q hz;
static Q clock43(void){
    Q q=0;
    if(!QueryPerformanceCounter(&q))fail("counter");
    return q;
}
static Q thread43(void){
    Q c,e,k,u;
    if(!GetThreadTimes((H)65,&c,&e,&k,&u)) return 0;
    return k+u;
}
static U crc(U v,const uint8_t *p,U n){
    while(n--)v=(v>>8)^crc_table[(v^*p++)&255];
    return v;
}
static void decode_bsd(U n,U index,U *planes){
    U got=0,stalled=0;
    uint8_t *p=input;
    while(n){
        U used=0;
        U rc=h264bsdDecode(&decoder43,p,n,index,&used);
        if(rc>H264BSD_HDRS_RDY || used>n || (!used && ++stalled>2))fail("bsd_decode");
        if(used)stalled=0;
        if(rc==H264BSD_PIC_RDY){
            U id,keyframe,err;
            uint8_t *picture=h264bsdNextOutputPicture(&decoder43,&id,&keyframe,&err);
            if(!picture || err || got++ || h264bsdPicWidth(&decoder43)!=50 ||
               h264bsdPicHeight(&decoder43)!=30)fail("bsd_frame");
            U layout[]={800,480,(U)picture,(U)(picture+384000),(U)(picture+480000),800,400,400};
            memcpy(planes,layout,sizeof(layout));
        }
        p+=used;n-=used;
    }
    if(got!=1)fail("bsd_count");
}
static void convert(const U *p){
    uint8_t *dst=packed;
    for(U y=0;y<480;y++){
        const uint8_t *l=(uint8_t*)p[2]+y*p[5];
        const uint8_t *u=(uint8_t*)p[3]+(y/2)*p[6];
        const uint8_t *v=(uint8_t*)p[4]+(y/2)*p[7];
        for(U x=0;x<400;x++){*dst++=*u++;*dst++=*l++;*dst++=*v++;*dst++=*l++;}
    }
}
