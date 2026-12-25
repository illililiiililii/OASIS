/* PC-only ARM. A driver overwrites the entire batch on every submission. */
#define exercise notify_checks
#include "ce_notify65.c"
#undef exercise

static unsigned sent, consumed;
#ifdef STREAM84_LARGE
static unsigned large, partial, peak;
#endif
static unsigned char byte_at(unsigned index)
{
    return (unsigned char)(index*37U ^ (index>>8) ^ (index>>16));
}

static CE_HANDLE stream(CE_HANDLE pipe, UsbNotify notify, void *arg, uint32_t flags,
                        uint32_t bytes, void *buf, uint32_t phy)
{
    if (signalled || !(flags & USB_IN) || !bytes || bytes % 512 || bytes > USB_BATCH_BYTES || buf != batch ||
        arg != &in.event || submissions != closes) ++bad;
    if (bad) return 0;
    ++submissions;
    length = submissions % 19 == 0 ? 0 :
             submissions % 3 == 0 ? 1 + ((submissions*97U) & 511) : bytes;
#ifdef STREAM84_LARGE
    if (bytes > 512) {
        ++large;
        if (length && length < bytes) ++partial;
        if (bytes > peak) peak = bytes;
    }
#else
    if (bytes != 512) ++bad;
#endif
    for (unsigned j=0; j<bytes; ++j)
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
#ifdef STREAM84_LARGE
    static uint8_t guarded[8194];
    uint8_t *dst = guarded + 1;
    const unsigned sizes[]={4,1023,513,1,1024,4096,8192,6,509,7680,4095,1025,5,511,8191,10};
    const unsigned rounds=512;
#else
    uint8_t *dst = data;
    const unsigned rounds=4096;
    const unsigned sizes[]={4,5,503,1,511,512,6,506,2,237,9,508,255,3,509,10};
#endif
    for (unsigned i=0; i<rounds; ++i) {
        unsigned cap=sizes[i%16];
#ifdef STREAM84_LARGE
        guarded[0]=0xa5;
        dst[cap]=0x5a;
#endif
        int count=i%3 ? read_pcm(&link,dst,cap) : read_link(&link,dst,cap);
#ifdef STREAM84_LARGE
        if (guarded[0]!=0xa5 || dst[cap]!=0x5a) return 11;
#endif
        if (!STREAM84_RESIDENT && count<0)
            return bad || elapsed!=20 || submissions!=380 || closes!=submissions ||
                   consumed!=sent || link.next_in!=0;
        if (count<=0 || (unsigned)count>cap || bad) return 100+i;
        for (int j=0; j<count; ++j)
            if (dst[j]!=byte_at(consumed++)) return 2;
        if (consumed>sent || link.offset>link.used ||
            submissions!=closes+!!link.next_in) return 3;
        if (link.next_in && link.offset!=link.used) return 4;
        if (sent-consumed != (link.next_in ? length : link.used-link.offset)) return 5;
    }
    /* Finish a pending prefetch, including a possible zero-length response. */
    while (link.next_in || link.offset!=link.used) {
        int n=read_link(&link,dst,512);
        if (n<=0 || n>512) return 6;
        for (int j=0; j<n; ++j)
            if (dst[j]!=byte_at(consumed++)) return 7;
    }
    if (bad || quarantines || sent!=consumed || !polls) return 8;
    if (submissions!=closes || status_calls!=submissions) return 9;
#ifdef STREAM84_LARGE
    if (peak!=USB_BATCH_BYTES || submissions!=372) return 12;
#ifdef OASIS_PCM_SPAN_TRIAL
    return consumed!=511611 || large!=117 || partial!=35;
#else
    return consumed!=390779 || large!=126 || partial!=38;
#endif
#else
    return !STREAM84_RESIDENT || submissions!=1781 || consumed!=719309;
#endif
}
