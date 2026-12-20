/* Synthetic telemetry only. Never construct a mapping, submit or retire work. */
#include "../src/ce/ce_vid_trial.h"
int exercise(void)
{
    OASISVidTrial t = {0};
    uint32_t src = 0x836000, dst[188];
    I30DspPages in = {0x31000000,0x83600000,4096,1,&src,1};
    I30DspPages out = {0x32000000,0x8364b000,188*4096,188,dst,1};
    for (unsigned i=0;i<188;++i) dst[i]=(out.pa+i*4096)>>8;
    OASISPool p = {0};
    OASISFrame f;
    if (!pool_claim(&p,4,2,1) || !pool_bind(&p,p.lease.key,&in,2517,&out,8,&f)) return 18;
    uint32_t start = 0xfffffff0U;
    trial_observe(&t,&p,&f,start,start,100);
    if (t.count || t.phase || trial_manual(&t,OASIS_OFF,&p,&f,&in,&out,8,start,100,40,100)) return 1;
    if (trial_manual(&t,OASIS_SINGLE,&p,&f,&in,&out,8,start,39,40,100)) return 2;
    ++dst[187];
    if (trial_manual(&t,OASIS_SINGLE,&p,&f,&in,&out,8,start,100,40,100) ||
        p.lease.state != I30_BOUND || t.phase) return 19;
    --dst[187];
    if (trial_manual(&t,OASIS_SINGLE,&p,&f,&in,&out,12,start,100,40,100)) return 20;
    if (!trial_manual(&t,OASIS_SINGLE,&p,&f,&in,&out,8,start,100,40,100)) return 3;
    OASISVidTrial initial=t;
    OASISPool pending=p;
    pending.lease.state=I30_DMA;
    pending.submission=1;
    lease_block(&pending.lease,I30_DMB,1);
    if (trial_watch(&t,&pending,start+1,80) || t.stop!=OASIS_PREEMPT ||
        pending.lease.state!=I30_DMA || pending.released) return 21;
    t=initial;
    pending=p;
    ++pending.lease.key.generation;
    if (trial_watch(&t,&pending,start+1,80) || t.stop!=OASIS_STALE) return 22;
    t=initial;
    p.submission=1;
    p.lease.state=I30_DMA;
    p.reply=1;
    trial_observe(&t,&p,&f,start,start+31,80);
    if (t.count || t.stop!=OASIS_NO_RETIREMENT || p.lease.state!=I30_DMA) return 4;
    t=initial;
    p.lease.blockers=I30_REAR;
    trial_observe(&t,&p,&f,start,start+31,80);
    if (t.stop!=OASIS_PREEMPT || t.phase) return 5;
    p.lease.blockers=0;
    p.lease.state=I30_RETIRE;
    p.writer=p.copied=p.retired_write=1;
    t=initial;
    trial_observe(&t,&p,&f,start,start+31,80);
    if (t.phase || t.stop!=OASIS_LIMIT || t.count!=1 || t.worst_ms!=31 ||
        t.min_free!=80 || t.total_ms!=31 || t.elapsed_ms!=31) return 6;
    t=initial;
    trial_observe(&t,&p,&f,start,start+101,80);
    if (t.stop!=OASIS_TIMEOUT || t.count) return 7;
    t=initial;
    trial_observe(&t,&p,&f,start,start+1,39);
    if (t.stop!=OASIS_MEMORY || t.count) return 8;
    t=initial;
    t.phase=OASIS_SEQUENCE;
    trial_observe(&t,&p,&f,start,start+31,80);
    trial_observe(&t,&p,&f,start,start+31,80);
    if (t.stop!=OASIS_STALE || t.count!=1) return 9;
    t=initial;
    t.phase=OASIS_SOAK;
    trial_observe(&t,&p,&f,start+1799990,start+1800000,80);
    if (t.phase || t.stop!=OASIS_TIMEOUT || t.count) return 10;
    t=initial;
    if (!trial_watch(&t,&p,start+99,50) || trial_watch(&t,&p,start+101,80) ||
        t.stop!=OASIS_TIMEOUT || t.min_free!=50 || p.lease.state!=I30_RETIRE) return 14;
    t=initial;
    if (!trial_watch(&t,&p,start+15,60) || trial_watch(&t,&p,start+14,60) ||
        t.stop!=OASIS_TIMEOUT) return 15;
    t=initial;
    t.phase=OASIS_SOAK;
    t.timeout_ms=1000;
    OASISPool other=p;
    OASISFrame frame=f;
    for (unsigned i=0;i<1800;++i) {
        uint32_t at=start+i*1000;
        if (!trial_watch(&t,&other,at+500,70)) return 16;
        trial_observe(&t,&other,&frame,at+990,at+1000,80);
        ++other.submission; ++other.retired_write;
        ++frame.frame; ++other.frame;
        ++frame.key.generation; ++other.lease.key.generation;
    }
    if (t.phase || t.stop!=OASIS_LIMIT || t.count!=1800 || t.min_free!=70 ||
        t.total_ms!=18000 || trial_millifps(&t)!=1000) return 17;
    t=initial;
    t.phase=OASIS_SEQUENCE;
    for (unsigned i=0;i<300;++i) {
        trial_observe(&t,&p,&f,start,start+32,80);
        ++p.submission; ++p.retired_write;
        ++f.frame; ++p.frame;
        ++f.key.generation; ++p.lease.key.generation;
        start+=33;
    }
    if (t.phase || t.stop!=OASIS_LIMIT || t.count!=300 || t.total_ms!=9600) return 11;
    if (trial_millifps(&t) != 30306 || trial_millifps(&initial)) return 12;
    t=initial;
    trial_stop(&t,OASIS_CANCEL);
    if (t.phase || t.stop!=OASIS_CANCEL || trial_manual(&t,OASIS_SINGLE,&p,&f,&in,&out,8,start,100,40,100))
        return 13;
    return 0;
}
