#include "../src/ce/experiments/ce_pcm_queue.h"
static I30PcmQueue full, masked;
static uint8_t a[I30_MIX_BLOCK_BYTES], b[I30_MIX_BLOCK_BYTES];
int exercise(void)
{
    uint64_t x, y;
    i30_pcm_init(&full); i30_pcm_init(&masked);
    for (unsigned i = 0; i < I30_MIX_BLOCK_BYTES; ++i) {
        a[i] = (uint8_t)(i * 73U + 91U);
        b[i] = (uint8_t)(i * 39U + 233U);
    }
    if (i30_pcm_push(&full, 0, a, sizeof(a)) != 1 || i30_pcm_push(&full, 1, b, sizeof(b)) != 1 ||
        i30_pcm_push(&masked, 0, a, sizeof(a)) != 1 || i30_pcm_push(&masked, 1, b, sizeof(b)) != 1)
        return 1;
    if (i30_pcm_prepare(&full, a, sizeof(a), &x) != 1 ||
        i30_pcm_prepare_mask(&masked, b, sizeof(b), &y, 2U) != 1 ||
        x != y || full.selected != masked.selected) return 2;
    for (unsigned i = 0; i < sizeof(a); i += 2U) {
        unsigned ar = (uint8_t)(i * 73U + 91U) | ((unsigned)(uint8_t)((i + 1U) * 73U + 91U) << 8);
        unsigned br = (uint8_t)(i * 39U + 233U) | ((unsigned)(uint8_t)((i + 1U) * 39U + 233U) << 8);
        int sum = (ar < 32768U ? (int)ar : (int)ar - 65536) +
                  (br < 32768U ? (int)br : (int)br - 65536);
        if (sum > 32767) sum = 32767;
        if (sum < -32768) sum = -32768;
        if (a[i] != b[i] || a[i + 1U] != b[i + 1U] ||
            a[i] != (uint8_t)sum || a[i + 1U] != (uint8_t)((uint16_t)sum >> 8)) return 3;
    }
    if (i30_pcm_finish(&full, x, 1) || i30_pcm_finish(&masked, y, 1) ||
        full.used[0] || full.used[1] || masked.used[0] || masked.used[1]) return 4;
    return 0;
}
