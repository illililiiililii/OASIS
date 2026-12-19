/* Freestanding test runtime for compiler-generated initialization. */
#include <stddef.h>
void *memset(void *dst, int value, size_t size)
{
    unsigned char *p = dst;
    while (size--) *p++ = (unsigned char)value;
    return dst;
}
#include "ce_dsp_lease.h"

#define CHECK(test) do { if (!(test)) return __LINE__; } while (0)
#define EVENT(e) lease_event(&l,k,I30_##e,&in,&out,8)
#define RESERVE() lease_reserve(&l,42,1)
#define BIND() lease_bind(&l,k,&in,2517,&out,8)
#define SUBMIT() lease_submit(&l,k,&in,&out,2517,8)

int probe(void)
{
    I30Lease l = {0};
    uint32_t src = 0x836000, dst[188], i;
    I30DspPages in = {0x31000000,0x83600000,4096,1,&src,1};
    I30DspPages out = {0x32000000,0x8364b000,188*4096,188,dst,1};
    I30LeaseKey k, old = {0};
    for (i=0; i<188; ++i) dst[i] = (out.pa + i*4096) >> 8;

    for (i=0; i<6; ++i) {
        CHECK(RESERVE());
        k = l.key;
        I30LeaseKey other = {43,1,k.generation}, slot = {42,2,k.generation};
        CHECK(!lease_bind(&l,other,&in,2517,&out,8));
        if (i==1) lease_block(&l,I30_REAR,1);
        CHECK(BIND());
        if (i==2) lease_block(&l,I30_REAR,1);
        if (i==1 || i==2) {
            CHECK(!SUBMIT());
        } else {
            CHECK(SUBMIT() && !SUBMIT());
            CHECK(!lease_complete(&l,other,&in,&out,8));
            CHECK(!lease_complete(&l,slot,&in,&out,8));
            CHECK(!lease_complete(&l,old,&in,&out,8));
            if (i==3) {
                lease_block(&l,I30_REAR,1);
                lease_block(&l,I30_DMB,1);
                lease_block(&l,I30_REAR,0);
            }
            CHECK(!EVENT(START_RELEASE) && !EVENT(SHOW));
            CHECK(lease_complete(&l,k,&in,&out,8) && !lease_complete(&l,k,&in,&out,8));
            if (i==4) {
                lease_block(&l,I30_DMB,1);
                lease_block(&l,I30_DMB,0);
                CHECK(!EVENT(SHOW));
            }
            if (!i || i==5) {
                CHECK(EVENT(SHOW));
                if (i==5) lease_block(&l,I30_REAR,1);
                CHECK(!EVENT(START_RELEASE) && EVENT(SCAN_ENDED));
            }
        }
        CHECK(!EVENT(SHOW) && !EVENT(UNMAPPED));
        CHECK(!lease_event(&l,other,I30_START_RELEASE,&in,&out,8));
        CHECK(EVENT(START_RELEASE) && !EVENT(START_RELEASE));
        CHECK(!RESERVE() && EVENT(UNMAPPED) && !EVENT(UNMAPPED));
        if (i && i!=4) CHECK(!RESERVE());
        lease_block(&l,I30_DMB|I30_REAR,0);
        old=k;
    }
    for (i=0; i<5; ++i) {
        I30Lease saved=l;
        CHECK(RESERVE());
        k=l.key;
        if (!i) {
            CHECK(!lease_bind(&l,k,&in,2517,0,8));
        } else if (i==1) {
            CHECK(BIND() && !lease_submit(&l,k,&in,0,2517,8));
        } else {
            CHECK(BIND() && SUBMIT());
            if (i==3) {
                lease_block(&l,I30_DMB,1);
                CHECK(lease_complete(&l,k,&in,&out,8) && EVENT(START_RELEASE));
            }
            if (i==4) CHECK(lease_complete(&l,k,&in,&out,8) && EVENT(SHOW));
            lease_fault(&l);
        }
        CHECK(l.state==I30_QUARANTINE && !RESERVE());
        CHECK(!lease_complete(&l,k,&in,&out,8) && !EVENT(SCAN_ENDED) && !EVENT(UNMAPPED));
        l=saved; /* independent test case only */
    }
    for (i=0; i<7; ++i) {
        I30Lease saved=l;
        I30DspPages src_now=in, dst_now=out;
        CHECK(RESERVE());
        k=l.key;
        CHECK(BIND());
        if (i==0) dst[187]^=1;
        if (i==1) dst_now.va+=4096;
        if (i==2) src_now.va+=4096;
        if (i==3) src_now.locked=0;
        if (i==4) dst_now.locked=0;
        CHECK(!lease_submit(&l,k,&src_now,&dst_now,i==5?2516:2517,i==6?9:8));
        if (i==0) dst[187]^=1;
        CHECK(l.state==I30_QUARANTINE && !SUBMIT() && !EVENT(START_RELEASE));
        l=saved;
    }
    for (i=0; i<6; ++i) {
        I30Lease saved=l;
        I30DspPages src_now=in, dst_now=out;
        CHECK(RESERVE());
        k=l.key;
        CHECK(BIND() && SUBMIT());
        if (i&1) lease_block(&l,I30_REAR,1);
        if (i==0) dst[187]^=1;
        if (i==1) dst_now.va+=4096;
        if (i==2) src_now.va+=4096;
        if (i==3) src_now.locked=0;
        if (i==4) dst_now.locked=0;
        CHECK(!lease_complete(&l,k,&src_now,&dst_now,i==5?9:8));
        if (i==0) dst[187]^=1;
        CHECK(l.state==I30_QUARANTINE && !EVENT(SHOW) && !EVENT(START_RELEASE));
        l=saved;
    }
    for (i=0; i<4; ++i) {
        I30Lease saved=l;
        CHECK(RESERVE());
        k=l.key;
        CHECK(BIND() && SUBMIT() && lease_complete(&l,k,&in,&out,8));
        if (i==1) {
            CHECK(EVENT(SHOW));
            lease_block(&l,I30_REAR,1);
        } else if (i>=2) {
            lease_block(&l,I30_DMB,1);
        }
        if (i==3) in.locked=0;
        else dst[187]^=1;
        CHECK(!(i==0 ? EVENT(SHOW) : i==1 ? EVENT(SCAN_ENDED) : EVENT(START_RELEASE)));
        CHECK(l.state==I30_QUARANTINE && !EVENT(UNMAPPED) && !RESERVE());
        if (i==3) in.locked=1;
        else dst[187]^=1;
        l=saved;
    }
    l.key.generation=UINT32_MAX;
    CHECK(!RESERVE());
    return 0;
}
