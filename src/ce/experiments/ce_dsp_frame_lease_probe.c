#include "../ce_minimal.h"
#include "ce_dsp_frame_lease.h"
#include "../ce_aa_ddraw.h"

typedef struct Fixture {
    I30DspFrameLease *lease;
    uint32_t ticket;
    unsigned directdraw_calls;
    unsigned gdi_calls;
    int directdraw_accepts;
    int permitted;
    int revoke_on_failure;
    unsigned queries;
    int gdi_result;
} Fixture;

static const I30VideoGeometry geometry = {4, 4, 0, 0, 4, 4};
static const uint8_t i420[24] = {81};

static int allowed(void *context, uint32_t ticket)
{
    Fixture *fixture = context;
    if (ticket != fixture->ticket || i30_dsp_frame_finish(fixture->lease, ticket) ||
        i30_dsp_frame_quarantine(fixture->lease, ticket))
        ExitThread(13);
    ++fixture->queries;
    return fixture->permitted;
}

static int directdraw(void *context, const I30VideoGeometry *g, const uint8_t *pixels)
{
    Fixture *fixture = context;
    if (g != &geometry || pixels != i420 ||
        i30_dsp_frame_finish(fixture->lease, fixture->ticket) ||
        i30_dsp_frame_quarantine(fixture->lease, fixture->ticket) ||
        i30_dsp_stream_drain(fixture->lease) ||
        i30_dsp_stream_retire(fixture->lease, fixture->ticket, ~0U))
        ExitThread(1);
    ++fixture->directdraw_calls;
    if (!fixture->directdraw_accepts && fixture->revoke_on_failure)
        fixture->permitted = 0;
    return fixture->directdraw_accepts;
}

static int gdi(void *context, const I30VideoGeometry *g, const uint8_t *pixels)
{
    Fixture *fixture = context;
    if (g != &geometry || pixels != i420)
        ExitThread(2);
    ++fixture->gdi_calls;
    return fixture->gdi_result;
}

static int present(Fixture *fixture)
{
    return i30_dsp_frame_present(fixture->lease, fixture->ticket, &geometry, i420,
                                 sizeof(i420), fixture, allowed, directdraw, gdi);
}

void i30_ce_entry(void)
{
    I30DspFrameLease lease = {0};
    if (i30_dsp_frame_begin(&lease, 0) || lease.ticket ||
        i30_dsp_frame_begin(&lease, -1) || i30_dsp_frame_begin(&lease, 2) || lease.ticket)
        ExitThread(12);
    Fixture fixture = {&lease, i30_dsp_frame_begin(&lease, 1), 0, 0, 0, 1, 0, 0, 1};
    uint32_t ticket = fixture.ticket;

    if (!ticket || i30_dsp_frame_begin(&lease, 1) ||
        i30_dsp_frame_observe(&lease, ticket, I30_DSP_CPU_VISIBLE) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_REPLY_OK) ||
        i30_dsp_frame_can_reuse_input(&lease, ticket) ||
        present(&fixture) != I30_DSP_FRAME_REJECTED ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_PIXELS_COMPLETE) ||
        present(&fixture) != I30_DSP_FRAME_REJECTED ||
        i30_dsp_frame_observe(&lease, ticket, I30_DSP_CPU_VISIBLE) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_OUTPUT_DMA_DONE) ||
        i30_dsp_frame_observe(&lease, ticket, I30_DSP_CPU_VISIBLE) ||
        present(&fixture) != I30_DSP_FRAME_REJECTED ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_OUTPUT_RETURNED) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_CPU_VISIBLE) ||
        i30_dsp_frame_observe(&lease, ticket, I30_DSP_NO_FRAME))
        ExitThread(3);

    I30VideoGeometry bad = {4, 4, 2, 0, 4, 4};
    if (i30_dsp_frame_present(&lease, ticket, &bad, i420, sizeof(i420),
                              &fixture, allowed, directdraw, gdi) != I30_DSP_FRAME_REJECTED ||
        i30_dsp_frame_present(&lease, ticket, &geometry, i420, sizeof(i420) - 1U,
                              &fixture, allowed, directdraw, gdi) != I30_DSP_FRAME_REJECTED ||
        present(&fixture) != I30_DSP_FRAME_PRESENTED ||
        present(&fixture) != I30_DSP_FRAME_REJECTED ||
        fixture.directdraw_calls != 1 || fixture.gdi_calls != 1 ||
        i30_dsp_frame_finish(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_INPUT_RETURNED) ||
        i30_dsp_frame_can_reuse_input(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_INPUT_DMA_DONE) ||
        !i30_dsp_frame_finish(&lease, ticket))
        ExitThread(4);

    uint32_t previous = ticket;
    ticket = i30_dsp_frame_begin(&lease, 1);
    if (!ticket || ticket == previous ||
        i30_dsp_frame_observe(&lease, previous, I30_DSP_REPLY_OK) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_NO_FRAME) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_REPLY_OK) ||
        i30_dsp_frame_finish(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_INPUT_RETURNED) ||
        i30_dsp_frame_can_reuse_input(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_INPUT_DMA_DONE) ||
        i30_dsp_frame_finish(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_OUTPUT_DMA_DONE) ||
        i30_dsp_frame_finish(&lease, ticket) ||
        !i30_dsp_frame_observe(&lease, ticket, I30_DSP_OUTPUT_RETURNED) ||
        !i30_dsp_frame_finish(&lease, ticket))
        ExitThread(6);

    fixture.ticket = i30_dsp_frame_begin(&lease, 1);
    fixture.directdraw_accepts = 1;
    if (!i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_PIXELS_COMPLETE) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_DMA_DONE) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_OUTPUT_DMA_DONE) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_OUTPUT_RETURNED) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_CPU_VISIBLE) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_REPLY_OK) ||
        !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_RETURNED) ||
        present(&fixture) != I30_DSP_FRAME_PRESENTED ||
        fixture.directdraw_calls != 2 || fixture.gdi_calls != 1 ||
        !i30_dsp_frame_finish(&lease, fixture.ticket))
        ExitThread(7);

    if (fixture.queries != 3) ExitThread(14);
    for (unsigned i = 0; i < 3; ++i) {
        fixture.ticket = i30_dsp_frame_begin(&lease, 1);
        fixture.directdraw_accepts = 0;
        fixture.revoke_on_failure = 1;
        fixture.permitted = i == 0 ? 0 : i == 1 ? -1 : 1;
        fixture.queries = fixture.directdraw_calls = fixture.gdi_calls = 0;
        const unsigned proof[] = {I30_DSP_REPLY_OK,I30_DSP_PIXELS_COMPLETE,
            I30_DSP_OUTPUT_DMA_DONE,I30_DSP_OUTPUT_RETURNED,I30_DSP_CPU_VISIBLE};
        for (unsigned j = 0; j < sizeof(proof)/sizeof(proof[0]); ++j)
            if (!i30_dsp_frame_observe(&lease, fixture.ticket, proof[j])) ExitThread(15);
        if (i30_dsp_frame_present(&lease, fixture.ticket, &geometry, i420, sizeof(i420),
                                  &fixture, 0, directdraw, gdi) != I30_DSP_FRAME_REJECTED ||
            present(&fixture) != I30_DSP_FRAME_DROPPED ||
            fixture.queries != (i == 2 ? 2U : 1U) || fixture.gdi_calls ||
            fixture.directdraw_calls != (unsigned)(i == 2) ||
            present(&fixture) != I30_DSP_FRAME_REJECTED ||
            i30_dsp_frame_finish(&lease, fixture.ticket) ||
            !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_RETURNED) ||
            i30_dsp_frame_finish(&lease, fixture.ticket) ||
            !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_DMA_DONE) ||
            !i30_dsp_frame_finish(&lease, fixture.ticket)) ExitThread(16);
    }
    /* Feed back the actual DirectDraw enum as well as unknown results.
     * Only a clean deferral may offer the same frame to a second backend. */
    const int cases[][3] = {
        {I30_DDRAW_REJECTED, 1, 0}, {2, 1, 0},
        {I30_DDRAW_DEFERRED, -1, 0}, {I30_DDRAW_DEFERRED, 2, 0},
        {I30_DDRAW_DEFERRED, 0, 0}, {I30_DDRAW_DEFERRED, 1, 1},
        {I30_DDRAW_PRESENTED, -1, 1}
    };
    for (unsigned i = 0; i < sizeof(cases)/sizeof(cases[0]); ++i) {
        fixture.ticket = i30_dsp_frame_begin(&lease, 1);
        fixture.permitted = 1;
        fixture.revoke_on_failure = 0;
        fixture.queries = fixture.directdraw_calls = fixture.gdi_calls = 0;
        fixture.directdraw_accepts = cases[i][0];
        fixture.gdi_result = cases[i][1];
        const unsigned proof[] = {I30_DSP_REPLY_OK, I30_DSP_PIXELS_COMPLETE,
            I30_DSP_OUTPUT_DMA_DONE, I30_DSP_OUTPUT_RETURNED, I30_DSP_CPU_VISIBLE};
        for (unsigned j = 0; j < sizeof(proof)/sizeof(proof[0]); ++j)
            if (!i30_dsp_frame_observe(&lease, fixture.ticket, proof[j])) ExitThread(22);
        const unsigned fallback = cases[i][0] == I30_DDRAW_DEFERRED;
        if (present(&fixture) != cases[i][2]) ExitThread(23 + i);
        if (fixture.queries != 1 + fallback || fixture.directdraw_calls != 1 ||
            fixture.gdi_calls != fallback || present(&fixture) != I30_DSP_FRAME_REJECTED ||
            i30_dsp_frame_finish(&lease, fixture.ticket) ||
            !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_DMA_DONE) ||
            i30_dsp_frame_finish(&lease, fixture.ticket) ||
            !i30_dsp_frame_observe(&lease, fixture.ticket, I30_DSP_INPUT_RETURNED) ||
            !i30_dsp_frame_finish(&lease, fixture.ticket)) ExitThread(30);
    }
    const unsigned dpb = I30_DSP_DPB_DMA_DONE | I30_DSP_DPB_RETURNED;
    if (i30_dsp_stream_retire(&lease, fixture.ticket, dpb) ||
        !i30_dsp_stream_drain(&lease) || i30_dsp_frame_begin(&lease, 1) ||
        i30_dsp_stream_retire(&lease, fixture.ticket, I30_DSP_DPB_DMA_DONE) ||
        i30_dsp_stream_retire(&lease, fixture.ticket, ~0U) ||
        i30_dsp_stream_retire(&lease, fixture.ticket, dpb | I30_DSP_CPU_VISIBLE) ||
        !i30_dsp_stream_retire(&lease, fixture.ticket, dpb) || i30_dsp_frame_begin(&lease, 1))
        ExitThread(8);

    I30DspFrameLease failed = {0};
    fixture.lease = &failed;
    fixture.ticket = i30_dsp_frame_begin(&failed, 1);
    const unsigned buffers[] = {I30_DSP_INPUT_DMA_DONE, I30_DSP_OUTPUT_DMA_DONE,
                                I30_DSP_INPUT_RETURNED, I30_DSP_OUTPUT_RETURNED};
    const unsigned all = dpb | buffers[0] | buffers[1] | buffers[2] | buffers[3];
    if (!fixture.ticket || i30_dsp_stream_retire(&failed, fixture.ticket, all) ||
        !i30_dsp_frame_quarantine(&failed, fixture.ticket) ||
        i30_dsp_frame_observe(&failed, fixture.ticket, I30_DSP_INPUT_RETURNED) ||
        i30_dsp_frame_can_reuse_input(&failed, fixture.ticket) ||
        present(&fixture) != I30_DSP_FRAME_REJECTED ||
        i30_dsp_stream_retire(&failed, fixture.ticket + 1, all) ||
        i30_dsp_stream_retire(&failed, fixture.ticket, ~0U) ||
        i30_dsp_stream_retire(&failed, fixture.ticket, all | (1U << 31)) ||
        i30_dsp_stream_retire(&failed, fixture.ticket, all & ~I30_DSP_DPB_DMA_DONE) ||
        i30_dsp_stream_retire(&failed, fixture.ticket, all & ~I30_DSP_DPB_RETURNED))
        ExitThread(9);
    for (unsigned n = 0; n < sizeof(buffers) / sizeof(buffers[0]); ++n) {
        if (i30_dsp_stream_retire(&failed, fixture.ticket, all & ~buffers[n]))
            ExitThread(10);
    }
    if (i30_dsp_frame_begin(&failed, 1) ||
        !i30_dsp_stream_retire(&failed, fixture.ticket, all) ||
        i30_dsp_frame_begin(&failed, 1))
        ExitThread(11);

    /* Check the complete event domain, including contradictory evidence.
     * Each decision uses a fresh copy of the real pre-retirement state. */
    for (unsigned mode = 0; mode < 2; ++mode) {
        I30DspFrameLease base = {0};
        uint32_t id = 0;
        if (mode) {
            id = i30_dsp_frame_begin(&base, 1);
            if (!id || !i30_dsp_frame_quarantine(&base, id)) ExitThread(17);
        } else if (!i30_dsp_stream_drain(&base)) {
            ExitThread(18);
        }
        unsigned successes = 0;
        for (unsigned mask = 0; mask < 1024; ++mask) {
            I30DspFrameLease probe = base;
            int result = i30_dsp_stream_retire(&probe, id, mask);
            if (result) {
                if ((mask & ~all) || (mask & dpb) != dpb || (mode && mask != all) ||
                    i30_dsp_stream_retire(&probe, id, mask)) ExitThread(19);
                ++successes;
            } else if (probe.state != base.state || probe.observed != base.observed ||
                       probe.ticket != base.ticket) ExitThread(20);
        }
        if (successes != (mode ? 1U : 16U)) ExitThread(21);
    }

    OutputDebugStringW(L"Frame lease: DMA, CPU visibility, frame and DPB return, and display fallback passed.\r\n");
    ExitThread(0);
}
