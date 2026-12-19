/* Freestanding test runtime for compiler-generated initialization. */
#include <stddef.h>
void *memset(void *dst, int value, size_t size)
{
    unsigned char *p = dst;
    while (size--) *p++ = (unsigned char)value;
    return dst;
}
#include "../ce_dsp_pool.h"
#define CHECK(x) do {if(!(x))return __LINE__;}while(0)
static int calls,fail;
static int cache(uint32_t va,uint32_t n){
    ++calls;
    if(fail==calls)return -1;
    return calls==1?(va==0x31000000 && n==4096):(va==0x32000000 && n==188*4096);
}
static int drop(const OASISFrame *f,uint32_t va,uint32_t pa,uint32_t n){
    ++calls;
    if(fail==calls)return -1;
    return calls==4?(va==0x32000000 && pa==f->dest && n==188*4096):
        (va==0x31000000 && pa==f->source && n==4096);
}
#define FREE() pool_release(&p,&f,&in,&out,8,drop)
#define SHOW(e) pool_display(&p,&f,I30_##e,&in,&out,8)
int probe(void){
    uint32_t src = 0x836000, dst[188], i;
    I30DspPages in = {0x31000000,0x83600000,4096,1,&src,1};
    I30DspPages out = {0x32000000,0x8364b000,188*4096,188,dst,1};

    for(i=0;i<188;++i)dst[i]=(out.pa+i*4096)>>8;
    for(int j=0;j<=8;j++){
        OASISPool p={0};
        OASISFrame f,old;
        fail=j;calls=0;
        CHECK(!pool_claim(&p,0,42,1) && pool_claim(&p,1,42,1));
        if(j==6){
            CHECK(!pool_bind(&p,p.lease.key,&in,2517,0,8,&f));
        }else{
            CHECK(pool_bind(&p,p.lease.key,&in,2517,&out,8,&f));
            int sent=pool_publish(&p,&f,&in,&out,8,cache,cache);
            CHECK(sent==(j!=1 && j!=2));
            if(sent){
                old=f;old.frame++;
                CHECK(!pool_retired_writer(&p,&old,&in,&out,8,cache) && calls==2);
                if(j==7){lease_block(&p.lease,I30_REAR,1);lease_block(&p.lease,I30_REAR,0);}
                CHECK(!FREE() && !SHOW(SHOW));
                CHECK(pool_retired_writer(&p,&f,&in,&out,8,cache)==(j!=3));
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache));
                if(j!=3){
                    CHECK(SHOW(SHOW)==(j!=7));
                    if(j!=7){
                        if(j==8)lease_block(&p.lease,I30_DMB,1);
                        CHECK(!FREE() && SHOW(SCAN_ENDED));
                    }
                    CHECK(FREE()==(j!=4 && j!=5));
                    CHECK(!FREE() && calls==(j==4?4:5));
                }
            }
        }
        if(j && j<7) CHECK(p.lease.state==I30_QUARANTINE && !pool_claim(&p,2,42,1));
        else{
            CHECK(!pool_claim(&p,1,42,1));
            CHECK(pool_claim(&p,2,42,1)==(j!=8));
        }
    }
    return 0;
}
