#include "../src/ce/experiments/ce_pcm_queue.h"

static I30PcmQueue q;
static uint8_t music[I30_MIX_BLOCK_BYTES], guide[I30_MIX_BLOCK_BYTES], out[I30_MIX_BLOCK_BYTES];

static void put(uint8_t *p, int32_t value)
{
    uint16_t raw = (uint16_t)value;
    p[0] = (uint8_t)raw;
    p[1] = (uint8_t)(raw >> 8);
}

static int32_t get(const uint8_t *p)
{
    uint32_t raw = (uint32_t)p[0] | ((uint32_t)p[1] << 8);
    return raw < 0x8000U ? (int32_t)raw : (int32_t)raw - 65536;
}

/* Simulate a host/device boundary without calling a real output API. */
static int mock_complete(uint64_t ticket, unsigned result)
{
    return i30_pcm_finish(&q, ticket, result == 0U); /* 0 accepted, 1 busy, 2 error */
}

static int queues_match_inputs(void)
{
    for (unsigned i = 0; i < I30_MIX_BLOCK_BYTES; ++i)
        if (q.pcm[0][i] != music[i] || q.pcm[1][i] != guide[i])
            return 0;
    return 1;
}

static int output_is_saturated_mix(void)
{
    for (unsigned i = 0; i < sizeof(out); i += 4U)
        if (get(out + i) != 32767 || get(out + i + 2U) != -32768)
            return 0;
    return 1;
}

int exercise(void)
{
    uint64_t old, ticket;
    for (unsigned i = 0; i < I30_MIX_BLOCK_BYTES; i += 4U) {
        put(music + i, 30000); put(music + i + 2U, -30000);
        put(guide + i, 10000); put(guide + i + 2U, -10000);
    }
    i30_pcm_init(&q);
    if (i30_pcm_push(&q, I30_MIX_MEDIA, music, 1920) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 0 || q.used[0] != 1920 ||
        i30_pcm_push(&q, I30_MIX_MEDIA, music, 1924) != 0 || q.used[0] != 1920)
        return 1;
    if (i30_pcm_push(&q, I30_MIX_MEDIA, music + 1920, 1920) != 1 ||
        i30_pcm_push(&q, I30_MIX_GUIDANCE, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1)
        return 2;
    if (!output_is_saturated_mix())
        return 3;
    old = ticket;
    if (i30_pcm_push(&q, 0, music, 4) != 0 || mock_complete(ticket, 1) ||
        q.used[0] != sizeof(music) || q.used[1] != sizeof(guide) || !queues_match_inputs() ||
        i30_pcm_finish(&q, old, 1) != -1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1 || ticket == old || !output_is_saturated_mix() ||
        mock_complete(ticket, 2) || q.used[0] != sizeof(music) ||
        q.used[1] != sizeof(guide) || !queues_match_inputs() ||
        i30_pcm_finish(&q, ticket, 1) != -1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1 || !output_is_saturated_mix() ||
        mock_complete(ticket, 0) || q.used[0] || q.used[1] ||
        i30_pcm_finish(&q, ticket, 1) != -1)
        return 4;
    /* STOP invalidates an outstanding render, but preserves the other queue. */
    if (i30_pcm_push(&q, 0, music, sizeof(music)) != 1 ||
        i30_pcm_push(&q, 1, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &old) != 1 || i30_pcm_stop(&q, 2) ||
        q.used[0] != sizeof(music) || q.used[1] || i30_pcm_finish(&q, old, 1) != -1 ||
        i30_pcm_push(&q, 1, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1 || ticket == old ||
        i30_pcm_finish(&q, old, 1) != -1 || i30_pcm_finish(&q, ticket, 1))
        return 5;
    /* A partial block survives another full stream's successful output. */
    if (i30_pcm_push(&q, 0, music, 1920) != 1 || i30_pcm_push(&q, 1, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1)
        return 6;
    for (unsigned i = 0; i < sizeof(out); i += 4U)
        if (get(out + i) != 10000 || get(out + i + 2U) != -10000)
            return 7;
    if (i30_pcm_finish(&q, ticket, 1) || q.used[0] != 1920 || q.used[1])
        return 8;
    if (i30_pcm_push(&q, 0, music + 1920, 1920) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &old) != 1 || i30_pcm_stop(&q, 3) ||
        i30_pcm_finish(&q, old, 1) != -1 || q.used[0] || q.used[1] ||
        i30_pcm_push(&q, 0, music, sizeof(music)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1 || ticket == old ||
        i30_pcm_finish(&q, old, 1) != -1 || q.used[0] != sizeof(music) ||
        i30_pcm_finish(&q, ticket, 1) || q.used[0])
        return 9;
    if (i30_pcm_push(&q, 1, guide, 1920) != 1 ||
        i30_pcm_push(&q, 0, music, sizeof(music)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != 1 ||
        i30_pcm_finish(&q, ticket, 2) != -1 || !q.active ||
        q.used[0] != sizeof(music) || q.used[1] != 1920)
        return 12;
    for (unsigned i = 0; i < sizeof(out); i += 4U)
        if (get(out + i) != 30000 || get(out + i + 2U) != -30000)
            return 13;
    if (i30_pcm_finish(&q, ticket, 1) || q.used[0] || q.used[1] != 1920 ||
        i30_pcm_stop(&q, 3))
        return 14;
    if (i30_pcm_push(&q, 0, music, 3) != -1 || i30_pcm_stop(&q, 4) != -1 ||
        i30_pcm_prepare(&q, out, sizeof(out)-1, &ticket) != -1)
        return 10;
    /* Borrow only the complete unaccompanied stream. The partial music
     * stays queued across rejection, retry, acceptance and a padded tail. */
    const uint8_t *view = NULL;
    q.attenuate_media = 1;
    for (unsigned i = 0; i < sizeof(out); ++i) out[i] = 0x5a;
    if (i30_pcm_push(&q, 0, music, 4) != 1 ||
        i30_pcm_push(&q, 1, guide, sizeof(guide)) != 1) return 15;
    for (unsigned retry = 0; retry < 2; ++retry) {
        if (i30_pcm_prepare_view(&q, out, sizeof(out), &ticket, 0, &view) != 1 ||
            view != q.pcm[1] || q.selected != 2 || i30_pcm_push(&q, 0, music, 4) != 0) return 16;
        for (unsigned i = 0; i < sizeof(out); ++i)
            if (view[i] != guide[i] || out[i] != 0x5a) return 17;
        if (i30_pcm_finish(&q, ticket, retry) || q.used[0] != 4 ||
            q.used[1] != (retry ? 0 : sizeof(guide))) return 18;
    }
    if (i30_pcm_push(&q, 1, guide, 4) != 1 ||
        i30_pcm_prepare_view(&q, out, sizeof(out), &ticket, 2, &view) != 1 ||
        view != out || get(view) != 10000 || get(view+2) != -10000) return 19;
    for (unsigned i = 4; i < sizeof(out); ++i) if (view[i]) return 20;
    if (i30_pcm_finish(&q, ticket, 1) || q.used[0] != 4 || q.used[1]) return 21;
    if (i30_pcm_push(&q, 0, music+4, sizeof(music)-4) != 1 ||
        i30_pcm_push(&q, 1, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare_view(&q, out, sizeof(out), &ticket, 0, &view) != 1 ||
        view != out || get(view) != 17500 || get(view+2) != -17500 ||
        i30_pcm_stop(&q, 3) || i30_pcm_finish(&q, ticket, 1) != -1) return 22;
    q.generation = UINT64_MAX;
    if (i30_pcm_push(&q, 0, music, sizeof(music)) != 1 ||
        i30_pcm_prepare(&q, out, sizeof(out), &ticket) != -1 || q.used[0] != sizeof(music))
        return 11;
    return 0;
}
