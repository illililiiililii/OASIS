/* PC-only ARM. A driver overwrites the entire batch on every submission. */
#define exercise notify_checks
#include "ce_notify65.c"
#undef exercise

static unsigned sent, consumed;
static unsigned char byte_at(unsigned index)
{
    return (unsigned char)(index*37U ^ (index>>8) ^ (index>>16));
}

static CE_HANDLE stream(CE_HANDLE pipe, UsbNotify notify, void *arg, uint32_t flags,
                        uint32_t bytes, void *buf, uint32_t phy)
{
    if (signalled || !(flags & USB_IN) || bytes != 512 || buf != batch ||
        arg != &in.event || submissions != closes) ++bad;
    ++submissions;
    length = submissions % 19 == 0 ? 0 :
             submissions % 3 == 0 ? 1 + ((submissions*97U) & 511) : 512;
    for (unsigned j=0; j<512; ++j)
        batch[j] = j < length ? byte_at(sent+j) : 0xee;
    sent += length;
    signalled=1;
    return (CE_HANDLE)4;
}

#ifndef STREAM84_RESIDENT
#define STREAM84_RESIDENT 1
#endif

int exercise(void)
{
    static const UsbFunctions api={.complete=ready,.status=status,
                                   .close_transfer=release,.bulk_transfer=stream};
    in.event=(CE_HANDLE)1;
    UsbLink link={.api=&api,.in65=&in,.out65=&out,.stage=USB_STAGE_VIDEO,
                  .batch=batch,.stop=(CE_HANDLE)3,.read_size=512,.resident=STREAM84_RESIDENT,.timeout=20,.poll=poll};
    const unsigned sizes[]={4,5,503,1,511,512,6,506,2,237,9,508,255,3,509,10};
    for (unsigned i=0; i<4096; ++i) {
        unsigned cap=sizes[i%16];
        int count=i%3 ? read_pcm(&link,data,cap) : read_link(&link,data,cap);
        if (!STREAM84_RESIDENT && count<0)
            return bad || elapsed!=20 || submissions!=380 || closes!=submissions ||
                   consumed!=sent || link.next_in!=0;
        if (count<=0 || (unsigned)count>cap || bad) return 100+i;
        for (int j=0; j<count; ++j)
            if (data[j]!=byte_at(consumed++)) return 2;
        if (consumed>sent || link.offset>link.used ||
            submissions!=closes+!!link.next_in) return 3;
        if (link.next_in && link.offset!=link.used) return 4;
        if (sent-consumed != (link.next_in ? length : link.used-link.offset)) return 5;
    }
    /* Finish a pending prefetch, including a possible zero-length response. */
    while (link.next_in || link.offset!=link.used) {
        int n=read_link(&link,data,512);
        if (n<=0 || n>512) return 6;
        for (int j=0; j<n; ++j)
            if (data[j]!=byte_at(consumed++)) return 7;
    }
    if (bad || quarantines || sent!=consumed || !polls) return 8;
    if (submissions!=closes || status_calls!=submissions) return 9;
    return !STREAM84_RESIDENT || submissions!=1781 || consumed!=719309;
}
