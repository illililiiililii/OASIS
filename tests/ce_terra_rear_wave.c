/* Real CE WaveOut owner and common PCM queue, with a simulated driver. */
#define I30_WAVE_ARM_TEST 1
#define exercise original_wave_exercise
#include "test_ce_wave.c"
#undef exercise
#include "../src/ce/experiments/ce_pcm_queue.h"

static I30PcmQueue queue_state;
static uint8_t media[3840], guide[3840], mixed[3840], silence[3840];

int exercise(void)
{
    uint64_t ticket;
    output = (Driver){0};
    i30_pcm_init(&queue_state);
    for (unsigned i=0; i<sizeof(media); i+=2) { media[i]=2; guide[i]=3; }
    if (i30_pcm_push(&queue_state, 0, media, sizeof(media)) != 1 ||
        i30_pcm_push(&queue_state, 1, guide, sizeof(guide)) != 1 ||
        i30_pcm_prepare(&queue_state, mixed, sizeof(mixed), &ticket) != 1) return 1;
    I30Playback *player = i30_playback_acquire();
    if (!player || i30_playback_write(player, mixed, sizeof(mixed)) ||
        i30_pcm_finish(&queue_state, ticket, 1)) return 2;
    if (!(output.slots[0]->dwFlags & WHDR_INQUEUE) || output.slots[0]->lpData[0] != 5) return 3;
    /* Model the rear-focus release order. Failure to reset means the driver
       still owns its queued header; the backing I30Playback must survive. */
    if (i30_pcm_stop(&queue_state, 3)) return 4;
    output.fail = RESET; output.fail_call = 1;
    if (i30_playback_release(player) != WAVERR_STILLPLAYING || !playback_allocated ||
        retained_playback != player || !(output.slots[0]->dwFlags & WHDR_INQUEUE) ||
        output.slots[0]->lpData[0] != 5 || i30_playback_acquire()) return 5;
    i30_wave_retry_pending();
    if (!playback_allocated || !output.live || retained_playback != player ||
        output.slots[0]->lpData[0] != 5 || output.calls[OPEN] != 1) return 6;
    output.fail_call = 0;
    i30_wave_retry_pending();
    if (playback_allocated || output.live || retained_playback) return 7;
    player = i30_playback_acquire();
    if (!player || i30_playback_write(player, silence, sizeof(silence)) ||
        output.slots[0]->lpData[0] || i30_playback_release(player) || output.live) return 8;
    return 0;
}
