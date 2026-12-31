/* Signed boundary, unchanged legacy request, malformed coordinate and action checks. */
#include "../src/ce/experiments/touch_swipe.h"
#define MOVE(x,y) ((I30_TOUCH_MOVE<<19)|((uint32_t)(y)<<10)|(uint32_t)(x))

int exercise(void)
{
    uint32_t a=MOVE(400,240),x=0,y=0;
    for(int v=0;v<2;v++)for(int major=-97+SWIPE_PART;major<=96;major+=16)for(int minor=-5;minor<=4;minor++){
        uint32_t b=MOVE(400+(v ? minor : major),240+(v ? major : minor));
        uint32_t legacy=pair_moves(a,b);
        if(swipe_reply(MOVE_PAIR_REQUEST,a,b)!=legacy || swipe_reply(0,a,b)!=a)return 1;
        uint32_t p=swipe_reply(MOVE_SWIPE_REQUEST,a,b);
        int small=major>=-32 && major<=31;
        int wide=!small && major>=-96 && major<=95 && minor>=-4 && minor<=3;
        if(small && p!=legacy)return 2;
        if(wide && (p>>30)!=1)return 3;
        if(!small && !wide){if(p!=a)return 4;continue;}
        if(!unpack_swipe(p,&x,&y) || x!=a || y!=b)return 5;
    }
    for(unsigned act=0;act<I30_TOUCH_MOVE;act++){
        uint32_t control=act<<19;
        if(swipe_reply(MOVE_SWIPE_REQUEST,control,a)!=control ||
           swipe_reply(MOVE_SWIPE_REQUEST,a,control)!=a)return 6;
    }
    if(swipe_reply(MOVE_SWIPE_REQUEST,MOVE(750,440),MOVE(800,440))!=MOVE(750,440))return 7;
    x=111;y=222;
    if(unpack_swipe(MOVE_SWIPE_TAG,&x,&y) ||
       unpack_swipe(MOVE_SWIPE_TAG|(64U<<19)|(470U<<10)|799U,&x,&y) ||
       unpack_swipe(MOVE_SWIPE_TAG|(1U<<29)|(64U<<19)|(479U<<10)|400U,&x,&y) ||
       unpack_swipe(a,&x,&y) || x!=111 || y!=222)return 8;
    return 0;
}
