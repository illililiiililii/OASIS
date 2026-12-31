/* Read the stored panel selection for an isolated media stream only.
 * Never acquire a device or change the stock mix or camera ownership. */
#ifndef OASIS_REVERSE_MUSIC_H
#define OASIS_REVERSE_MUSIC_H
#include "audio54.h"

static inline unsigned reverse_music(Audio54 *a,O53Input in,int routing,uint32_t now)
{
    O53Plan plan;
    unsigned reduction=0;
    in.preference=O53_KEEP;
    if (routing>=0 && routing<=31 && (routing&3)!=3 && in.safe_music==1 &&
        in.power==1 && in.route_known==1 && in.reverse==1) {
        in.preference=(unsigned)routing&3;
        reduction=20U*(1U+(((unsigned)routing>>2)&3U));
    }
    return plan54(a,in,reduction,now,&plan);
}
#endif
