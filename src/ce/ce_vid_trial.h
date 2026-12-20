/* .061 service-bench observer only. No driver dispatch, memory access through
 * frame addresses, or changes to lease state. A trial cannot grant ownership.
 * One serialized, zero-initialized instance per manual observation. Never
 * persist it, or start it from the saved decoder preference. */
#ifndef OASIS_VID_TRIAL_H
#define OASIS_VID_TRIAL_H
#include "ce_dsp_pool.h"

enum OASISTrialPhase { OASIS_OFF, OASIS_SINGLE, OASIS_SEQUENCE, OASIS_SOAK };
enum OASISTrialStop {
    OASIS_RUNNING, OASIS_LIMIT, OASIS_PREEMPT, OASIS_STALE,
    OASIS_NO_RETIREMENT, OASIS_TIMEOUT, OASIS_MEMORY, OASIS_CANCEL
};

typedef struct {
    enum OASISTrialPhase phase;
    enum OASISTrialStop stop;
    uint32_t epoch, frame, generation, handle, slot;
    uint32_t start_ms, elapsed_ms, polled_ms, count, worst_ms, min_free, free_floor, timeout_ms;
    uint32_t source, dest;
    uint64_t last_work, last_write, total_ms;
} OASISVidTrial;

static inline int trial_stop(OASISVidTrial *t, enum OASISTrialStop why)
{
    if (!t || !t->phase) return 0;
    t->stop = why == OASIS_RUNNING ? OASIS_CANCEL : why;
    t->phase = OASIS_OFF;
    return 0;
}

/* Request diagnostics only after an independent provider has claimed and
 * bound the existing pool. The caller sets the measured board-specific
 * memory floor and per-frame watchdog. Zero means unknown, so refuse. */
static inline int trial_manual(OASISVidTrial *t, enum OASISTrialPhase phase,
    const OASISPool *p, const OASISFrame *f,
    const I30DspPages *in, const I30DspPages *out, unsigned shift,
    uint32_t now, uint32_t free_bytes,
    uint32_t floor_bytes, uint32_t timeout_ms)
{
    if (!t || t->phase || t->stop || phase < OASIS_SINGLE || phase > OASIS_SOAK ||
        !p || !pool_matches(p,f) || p->lease.state != I30_BOUND ||
        p->lease.revoked || p->lease.blockers || p->scan || p->released ||
        p->writer || p->reply || p->copied || !floor_bytes || free_bytes < floor_bytes ||
        !timeout_ms || timeout_ms > 0x7fffffffU) return 0;
    /* A BOUND flag is insufficient. Validate the caller's current page
     * vectors without faulting or changing the real lease from an observer. */
    I30Lease check = p->lease;
    if (!check.key.handle || check.key.handle == UINT32_MAX || !check.key.slot ||
        check.key.slot > 16 || check.bytes > 300u*1024u ||
        !lease_mapping(&check, in, out, check.bytes, shift)) return 0;
    *t = (OASISVidTrial){.phase=phase,.epoch=f->epoch,.frame=f->frame,
        .generation=f->key.generation,.handle=f->key.handle,.slot=f->key.slot,
        .source=f->source,.dest=f->dest,.start_ms=now,.min_free=free_bytes,.free_floor=floor_bytes,.timeout_ms=timeout_ms,
        .last_work=p->submission,.last_write=p->retired_write};
    return 1;
}

/* Serialized periodic check even when a completion never arrives. The
 * budget covers a whole frame interval including input stalls. Polling
 * cannot extend it or return an in-flight buffer to the allocator. */
static inline int trial_watch(OASISVidTrial *t, const OASISPool *p,
    uint32_t now, uint32_t free_bytes)
{
    if (!t || !t->phase) return 0;
    if (!p || p->lease.revoked || p->lease.blockers)
        return trial_stop(t,OASIS_PREEMPT);
    if (p->released || p->owner_epoch != t->epoch || p->frame != t->frame ||
        p->lease.key.generation != t->generation ||
        p->lease.src != t->source || p->lease.dst != t->dest ||
        p->lease.key.handle != t->handle || p->lease.key.slot != t->slot)
        return trial_stop(t,OASIS_STALE);
    uint32_t elapsed = now - t->start_ms;
    if (elapsed < t->polled_ms || elapsed > 0x7fffffffU ||
        elapsed - t->elapsed_ms > t->timeout_ms)
        return trial_stop(t,OASIS_TIMEOUT);
    t->polled_ms = elapsed;
    if (free_bytes < t->min_free) t->min_free = free_bytes;
    if (free_bytes < t->free_floor) return trial_stop(t,OASIS_MEMORY);
    return 1;
}

/* Called on the worker at snapshot, before any rebind or release. Count
 * only an independently retired writer with a detached CPU copy. This
 * measures submission through copy, never presentation or physical FPS. */
static inline int trial_observe(OASISVidTrial *t, const OASISPool *p,
    const OASISFrame *f, uint32_t submitted_ms, uint32_t now, uint32_t free_bytes)
{
    if (!trial_watch(t,p,now,free_bytes)) return 0;
    if (!pool_matches(p,f) || f->epoch != t->epoch || f->frame != t->frame ||
        f->key.generation != t->generation || f->key.handle != t->handle ||
        f->key.slot != t->slot || f->source != t->source || f->dest != t->dest ||
        p->submission <= t->last_work)
        return trial_stop(t,OASIS_STALE);
    if (p->lease.state != I30_RETIRE || !p->reply || !p->writer || !p->copied ||
        p->scan || p->released || p->retired_write <= t->last_write)
        return trial_stop(t,OASIS_NO_RETIREMENT);
    uint32_t elapsed = t->polled_ms, duration = now - submitted_ms;
    if (duration > elapsed - t->elapsed_ms)
        return trial_stop(t,OASIS_TIMEOUT);
    t->elapsed_ms = elapsed;
    if (duration > t->worst_ms) t->worst_ms = duration;
    t->total_ms += duration;
    t->last_work = p->submission;
    t->last_write = p->retired_write;
    ++t->count;
    if (t->phase == OASIS_SINGLE || (t->phase == OASIS_SEQUENCE && t->count == 300) ||
        (t->phase == OASIS_SOAK && elapsed >= 1800000U))
        return trial_stop(t,OASIS_LIMIT);
    if (t->frame == UINT32_MAX || t->generation == UINT32_MAX || t->count == UINT32_MAX)
        return trial_stop(t,OASIS_STALE);
    ++t->frame;
    ++t->generation;
    return 1; /* observation remains open, never permission to submit */
}

/* Report completed detached copies in thousandths of a frame per second.
 * No interval means no rate. Caller computes this off the critical path. */
static inline uint64_t trial_millifps(const OASISVidTrial *t)
{
    return t && t->elapsed_ms ? (uint64_t)t->count * 1000000U / t->elapsed_ms : 0;
}
#endif
