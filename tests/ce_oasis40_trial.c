/* Synthetic telemetry only. Never construct a mapping, submit or retire work. */
#include "../src/ce/ce_vid_trial.h"
int exercise(void)
{
    OASISVidTrial t = {0};
    OASISPool p = {.lease={.key={2,1,9},.state=I30_BOUND}, .owner_epoch=4,.frame=11};
    OASISFrame f = {p.lease.key,4,11,0,0};
    uint32_t start = 0xfffffff0U;
    trial_observe(&t,&p,&f,start,start,100);
    if (t.count || t.phase || trial_manual(&t,OASIS_OFF,&p,&f,start,100,40,100)) return 1;
    if (trial_manual(&t,OASIS_SINGLE,&p,&f,start,39,40,100)) return 2;
    if (!trial_manual(&t,OASIS_SINGLE,&p,&f,start,100,40,100)) return 3;
    OASISVidTrial initial=t;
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
    if (t.phase || t.stop!=OASIS_LIMIT || t.count!=1 || t.total_ms!=10) return 10;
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
    if (t.phase || t.stop!=OASIS_CANCEL || trial_manual(&t,OASIS_SINGLE,&p,&f,start,100,40,100))
        return 13;
    return 0;
}
