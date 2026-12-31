#include "../src/ce/experiments/touch_pair.h"
typedef struct { CE_HANDLE window; unsigned pointer_down; } Projection;
static unsigned calls, detail_seen, reply, timed_out, wrong;
static int32_t SendMessageTimeout(CE_HANDLE window,unsigned code,uint32_t request,
                                  int32_t detail,unsigned flags,unsigned timeout,uint32_t *sample)
{
    if(window!=(CE_HANDLE)1 || code!=I30_TOUCH_MESSAGE || request!=I30_TOUCH_READ ||
       flags || timeout!=100) wrong=1;
    ++calls;
    detail_seen=detail;
    *sample=reply;
    return !timed_out;
}

static int touch_window(Projection *p,unsigned request,uint32_t *sample)
{
    return SendMessageTimeout(p->window,I30_TOUCH_MESSAGE,request,0,0,100,sample);
}
#include "../src/ce/experiments/touch_read.inc"

int exercise(void)
{
    Projection p={(CE_HANDLE)1,0};
    uint32_t first=(I30_TOUCH_MOVE<<19)|(471<<10)|768;
    uint32_t second=(I30_TOUCH_MOVE<<19)|(439<<10)|799;
    uint32_t pending=0,sample=0;
    reply=(I30_TOUCH_DOWN<<19)|(472<<10)|773;
    if(!read_moves(&p,0,&sample,&pending) || detail_seen || pending || sample!=reply)return 1;
    p.pointer_down=1;
#ifdef CHECK_A011_WIDE
    uint32_t far=(I30_TOUCH_MOVE<<19)|(471<<10)|710;
    reply=swipe_reply(MOVE_SWIPE_REQUEST,first,far);
    timed_out=1;
    if(read_moves(&p,1,&sample,&pending) || pending || detail_seen!=MOVE_SWIPE_REQUEST)return 21;
    timed_out=0;
    if(!read_moves(&p,1,&sample,&pending) || sample!=first || pending!=far || calls!=3)return 22;
    if(!read_moves(&p,2,&sample,&pending) || sample!=far || pending || calls!=3)return 23;
    reply=first;
    if(!read_moves(&p,1,&sample,&pending) || sample!=first || pending)return 24;
    reply=MOVE_SWIPE_TAG;
    if(!read_moves(&p,1,&sample,&pending) || sample!=I30_TOUCH_RESET || pending)return 25;
    calls=1;
#endif
    reply=pair_moves(first,second);
    timed_out=1;
    if(read_moves(&p,1,&sample,&pending) || pending)return 2;
#ifdef CHECK_A011_WIDE
    if(detail_seen!=MOVE_SWIPE_REQUEST)return 26;
#else
    if(detail_seen!=MOVE_PAIR_REQUEST)return 2;
#endif
    timed_out=0;
    if(!read_moves(&p,1,&sample,&pending) || sample!=first || pending!=second || calls!=3)return 3;
    if(!read_moves(&p,2,&sample,&pending) || sample!=second || pending || calls!=3)return 4;
    reply=first;
    if(!read_moves(&p,3,&sample,&pending) || detail_seen || pending || sample!=first)return 5;
    reply=0xffffffffU;
    if(!read_moves(&p,0,&sample,&pending) || sample!=I30_TOUCH_RESET || pending)return 6;
    reply=(I30_TOUCH_UP<<19)|(439<<10)|799;
    if(!read_moves(&p,1,&sample,&pending) || sample!=reply || pending)return 7;
    return wrong || calls!=6;
}
