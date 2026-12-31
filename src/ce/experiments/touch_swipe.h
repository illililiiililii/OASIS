/* Optional lossless MOVE reply for long, nearly axial drags.
 * Old windows answer the new request with one ordinary sample. Never
 * send a wide reply unless the reader explicitly requested this format. */
#ifndef OASIS_TOUCH_SWIPE_H
#define OASIS_TOUCH_SWIPE_H
#include "touch_pair.h"

enum { MOVE_SWIPE_REQUEST = 0x4f415033 };
#define MOVE_SWIPE_TAG 0x40000000U

/* 01 | vertical | signed short delta + 4 | long code | y | x.
 * Long codes 0..63 mean -96..-33 and 64..127 mean +32..+95.
 * A legacy pair (bit 31) is unambiguous even when bit 30 is also set. */
static inline uint32_t swipe_reply(uint32_t request,uint32_t first,uint32_t next)
{
    if (request!=MOVE_SWIPE_REQUEST && request!=MOVE_PAIR_REQUEST) return first;
    uint32_t pair=pair_moves(first,next);
    if (request!=MOVE_SWIPE_REQUEST || pair!=first ||
        I30_TOUCH_ACTION(first)!=I30_TOUCH_MOVE || I30_TOUCH_ACTION(next)!=I30_TOUCH_MOVE)
        return pair;
    unsigned x=I30_TOUCH_X(first), y=I30_TOUCH_Y(first);
    unsigned nx=I30_TOUCH_X(next), ny=I30_TOUCH_Y(next);
    if (x>=800 || nx>=800 || y>=480 || ny>=480) return first;
    int dx=(int)nx-(int)x, dy=(int)ny-(int)y;
    unsigned vertical=(dx>=-4 && dx<=3);
    int major=vertical ? dy : dx, minor=vertical ? dx : dy;
    if (minor < -4 || minor>3 || major < -96 || major>95 ||
        (major>=-32 && major<=31)) return first;
    unsigned code=(unsigned)(major<0 ? major+96 : major+32);
    return MOVE_SWIPE_TAG | (vertical<<29) | ((unsigned)(minor+4)<<26) |
           (code<<19) | (y<<10) | x;
}

/* Call only on a tagged reply. Leave both outputs untouched on failure. */
static inline int unpack_swipe(uint32_t packed,uint32_t *first,uint32_t *next)
{
    if (packed&MOVE_PAIR_TAG) return unpack_moves(packed,first,next);
    if (!(packed&MOVE_SWIPE_TAG)) return 0;
    unsigned x=I30_TOUCH_X(packed), y=I30_TOUCH_Y(packed);
    unsigned code=(packed>>19)&127U;
    int major=(int)code-(code<64 ? 96 : 32);
    int minor=(int)((packed>>26)&7U)-4;
    unsigned vertical=(packed>>29)&1U;
    int nx=(int)x+(vertical ? minor : major);
    int ny=(int)y+(vertical ? major : minor);
    if (x>=800 || y>=480 || (unsigned)nx>=800 || (unsigned)ny>=480) return 0;
    *first=(I30_TOUCH_MOVE<<19)|(y<<10)|x;
    *next=(I30_TOUCH_MOVE<<19)|((unsigned)ny<<10)|(unsigned)nx;
    return 1;
}
#endif
