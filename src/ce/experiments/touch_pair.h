/* Private scalar reply for two consecutive MOVE samples. DOWN, UP and
 * reset are always separate. An older reader supplies zero as detail and
 * an older window ignores the new detail and returns just one sample. */
#ifndef OASIS_TOUCH_PAIR_H
#define OASIS_TOUCH_PAIR_H
#include "../ce_aa_native_display.h"
enum { MOVE_PAIR_REQUEST = 0x4f415032 };
#define MOVE_PAIR_TAG 0x80000000U

static inline uint32_t pair_moves(uint32_t first, uint32_t next)
{
    if (I30_TOUCH_ACTION(first)!=I30_TOUCH_MOVE || I30_TOUCH_ACTION(next)!=I30_TOUCH_MOVE)
        return first;
    unsigned x=I30_TOUCH_X(first), y=I30_TOUCH_Y(first);
    unsigned nx=I30_TOUCH_X(next), ny=I30_TOUCH_Y(next);
    unsigned dx=nx+32U-x, dy=ny+32U-y;
    if (x>=800 || nx>=800 || y>=480 || ny>=480 || dx>63 || dy>63)
        return first;
    return MOVE_PAIR_TAG | (dy<<25) | (dx<<19) | (y<<10) | x;
}

static inline int unpack_moves(uint32_t packed, uint32_t *first, uint32_t *second)
{
    unsigned x=I30_TOUCH_X(packed), y=I30_TOUCH_Y(packed);
    unsigned nx=x+((packed>>19)&63U)-32U, ny=y+((packed>>25)&63U)-32U;
    if (!(packed&MOVE_PAIR_TAG) || x>=800 || y>=480 || nx>=800 || ny>=480)
        return 0;
    *first=(I30_TOUCH_MOVE<<19) | (y<<10) | x;
    *second=(I30_TOUCH_MOVE<<19) | (ny<<10) | nx;
    return 1;
}
#endif
