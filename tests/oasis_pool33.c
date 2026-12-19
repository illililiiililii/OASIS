/* Freestanding test runtime for compiler-generated initialization. */
#include <stddef.h>
void *memset(void *dst, int value, size_t size)
{
    unsigned char *p = dst;
    while (size--) *p++ = (unsigned char)value;
    return dst;
}
void *memcpy(void *dst,const void *src,size_t size){
    unsigned char *p=dst;
    const unsigned char *q=src;
    while(size--) *p++=*q++;
    return dst;
}
#define OASIS_CE061_VM
#include "../ce_dsp_pool.h"
#define CHECK(x) do {if(!(x))return __LINE__;}while(0)
static int calls,fail;
uint32_t VirtualQuery(const void *ptr,OASISRegion *m,uint32_t size){
    uint32_t va=(uintptr_t)ptr;
    int output=va>=0x32000000;
    if(size!=28) return 0;
    m->base=va;
    m->bytes=4096;
    m->allocation=output?0x32000000:0x31000000;
    m->protect=4;
    m->state=calls>=(output?4:5)?OASIS_FREE:OASIS_COMMITTED;
    if(fail==13 && va==0x320bb000 && calls==4) m->state=OASIS_COMMITTED;
    if(fail==14 && !output && calls==5) m->state=0x2000;
    if(fail==15 && output && calls==5) m->state=OASIS_COMMITTED;
    if(fail==16 && output) m->bytes=0;
    if(fail==17 && output) m->allocation+=4096;
    if(fail==18 && output) return 24;
    if(fail==19 && output) m->protect|=0x100;
    return 28;
}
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
#define FREE() pool_release_ce061(&p,&f,&in,&out,8,drop)
#define SCAN(id) pool_begin_scan(&p,&f,&in,&out,8,id)
#define END() pool_end_scan(&p,&end,&in,&out,8)
static int rows,cut;
static int granted(const OASISFrame *f){return ++rows!=cut && f->epoch==1;}
int probe(void){
    uint32_t src = 0x836000, dst[188], i;
    I30DspPages in = {0x31000000,0x83600000,4096,1,&src,1};
    I30DspPages out = {0x32000000,0x8364b000,188*4096,188,dst,1};

    for(i=0;i<188;++i)dst[i]=(out.pa+i*4096)>>8;
    in.locked=-1;
    CHECK(!i30_dsp_video_pair(&in,2517,&out,8));
    in.locked=1;
    for(int j=0;j<=26;j++){
        OASISPool p={0};
        OASISFrame f,old;
        fail=j;calls=0;
        CHECK(!pool_claim(&p,0,42,1) && pool_claim(&p,1,42,1));
        if(j==6){
            CHECK(!pool_bind(&p,p.lease.key,&in,2517,0,8,&f));
        }else{
            CHECK(pool_bind(&p,p.lease.key,&in,2517,&out,8,&f));
            OASISVid061 req;
            int sent=pool_publish(&p,&f,&in,&out,8,cache,cache,0x100000001ULL,&req);
            CHECK(sent==(j!=1 && j!=2));
            if(sent){
                OASISCompletion c={f,0x100000001ULL,71,71,71,2517,768000,0,0,0};
                CHECK(req.input_va==in.va && req.output_va==out.va && !req.input_pa &&
                      !req.output_pa && req.input_size==2517 && req.reserved34[1]==UINT32_MAX);
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c));
                OASISPool alt=p;
                CHECK(!pool_vid_reply(&alt,&f,c.work_id,&req,1,0) && alt.lease.state==I30_QUARANTINE);
                req.input_pa=in.pa;req.output_pa=out.pa;
                req.reserved34[1]=2517;req.reserved34[2]=1;
                alt=p;
                CHECK(!pool_vid_reply(&alt,&f,c.work_id,&req,1,0) && alt.lease.state==I30_QUARANTINE);
                req.status=0;
                CHECK(!pool_vid_reply(&p,&f,c.work_id-1,&req,1,0));
                CHECK(pool_vid_reply(&p,&f,c.work_id,&req,1,0) && p.lease.state==I30_DMA);
                CHECK(!pool_vid_reply(&p,&f,c.work_id,&req,1,0));
                old=f;old.frame++;
                CHECK(!pool_retired_writer(&p,&old,&in,&out,8,cache,&c) && calls==2);
                if(j==7){lease_block(&p.lease,I30_REAR,1);lease_block(&p.lease,I30_REAR,0);}
                CHECK(!FREE() && !SCAN(17));
                c.work_id=1;
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c));
                c.work_id=p.submission;c.pending=1;
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c));
                c.pending=0;c.retained=1;
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c) && calls==2 && !FREE());
                c.retained=0;
                if(j>=20){
                    if(j==20)c.error=1;
                    if(j==21)c.visible_through--;
                    if(j==22)c.released_through--;
                    if(j==23)c.consumed--;
                    if(j==24)c.produced--;
                    if(j==25)p.retired_write=71;
                    if(j==26)p.retired_write=0x100000047ULL;
                    CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c));
                    CHECK(p.lease.state==I30_QUARANTINE && !FREE() && calls==2);
                    continue;
                }
                CHECK(pool_retired_writer(&p,&f,&in,&out,8,cache,&c)==(j!=3));
                CHECK(!pool_retired_writer(&p,&f,&in,&out,8,cache,&c));
                if(j!=3){
                    CHECK(p.retired_write==71);
                    if(j>=9 && j<=12){
                        OASISPacket *buf=(OASISPacket *)0x33000000;
                        I30DdrawCopy msg={1,1,buf};
                        rows=0;cut=j==10?23:0;
                        if(j==9){
                            for(unsigned x=0;x<192000;x++)buf->pixels[x]=0;
                        }
                        if(j==11)buf=(OASISPacket *)(uintptr_t)out.va;
                        CHECK(pool_snapshot(&p,&f,&in,&out,8,buf,sizeof(*buf)-(j==12),
                                            granted,&msg)==(j==9));
                        if(j==9){
                            CHECK(msg.data==buf && msg.size==768024 && rows==481);
                            const volatile uint32_t *expected=(volatile uint32_t *)(uintptr_t)out.va;
                            for(unsigned x=0;x<192000;x++) CHECK(buf->pixels[x]==expected[x]);
                            CHECK(i30_ddraw_packet_pixels(&buf->shape,msg.tag)==768000);
                            /* Reuse the locked pair without any allocator call.
                             * Each branch starts at a completed detached copy. */
                            OASISPool q=p;
                            OASISFrame next;
#define AGAIN(n) pool_next_au(&q,&f,&in,&out,8,n,granted,&next)
                            CHECK(!AGAIN(0) && !AGAIN(4097));
                            lease_block(&q.lease,I30_REAR,1);
                            lease_block(&q.lease,I30_REAR,0);
                            CHECK(!AGAIN(12));
                            q=p;
                            cut=rows+1;
                            CHECK(!AGAIN(12) && !AGAIN(12));
                            q=p;
                            dst[187]++;
                            CHECK(!AGAIN(12) && q.lease.state==I30_QUARANTINE);
                            dst[187]--;
                            q=p;
                            CHECK(AGAIN(4096) && !AGAIN(4096));
                            CHECK(!pool_matches(&q,&f) && !lease_matches(&q.lease,f.key));
                            CHECK(q.submission==c.work_id && q.retired_write==71 && calls==3);
                            calls=0;
                            CHECK(pool_publish(&q,&next,&in,&out,8,cache,cache,c.work_id+1,&req));
                            CHECK(!q.reply && !req.output_pa && req.reserved34[2]==UINT32_MAX);
                            req.input_pa=in.pa;req.output_pa=out.pa;
                            req.status=0;req.reserved34[1]=4096;req.reserved34[2]=0;
                            CHECK(!pool_vid_reply(&q,&f,c.work_id+1,&req,1,0));
                            CHECK(pool_vid_reply(&q,&next,c.work_id+1,&req,1,0));
                            CHECK(!pool_retired_writer(&q,&next,&in,&out,8,cache,&c));
                            c.identity=next;
                            c.work_id++;
                            c.consumed=4096;
                            c.last_write=c.visible_through=c.released_through=72;
                            c.pending=1;
                            CHECK(!pool_retired_writer(&q,&next,&in,&out,8,cache,&c));
                            CHECK(!pool_release_ce061(&q,&next,&in,&out,8,drop) && calls==2);
                            lease_block(&q.lease,I30_DMB,1);
                            c.pending=0;
                            CHECK(pool_retired_writer(&q,&next,&in,&out,8,cache,&c));
                            CHECK(q.lease.state==I30_RETIRE && !q.copied && calls==3);
#undef AGAIN
                        }else CHECK(!msg.data && !msg.tag && !msg.size);
                        CHECK((j!=10 || rows==23) && !SCAN(17) && FREE() && !FREE());
                        continue;
                    }
                    CHECK(!SCAN(0) && SCAN(17)==(j!=7));
                    if(j!=7){
                        if(j==8)lease_block(&p.lease,I30_DMB,1);
                        OASISScanEnd end={f,c.work_id,17,17,0,0,0};
                        CHECK(!FREE() && !SCAN(18));
                        end.identity.frame++;
                        CHECK(!END());
                        end.identity=f;
                        end.work_id--;
                        CHECK(!END());
                        end.work_id++;
                        end.display_id--;
                        CHECK(!END());
                        end.display_id++;
                        end.active_banks=2;
                        CHECK(!END() && !FREE());
                        end.active_banks=0;
                        end.pending_reads=1;
                        CHECK(!END() && !FREE());
                        end.pending_reads=0;
                        end.retired_id--;
                        CHECK(!END() && !FREE());
                        end.retired_id++;
                        CHECK(END() && !END());
                    }
                    if(j>=13){
                        CHECK(!FREE() && !FREE() && p.lease.state==I30_QUARANTINE);
                        CHECK(calls==(j==13?4:j<=15?5:3));
                        CHECK(!pool_claim(&p,2,42,1));
                        continue;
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
