#include "../src/ce/experiments/ce_guidance_trial.h"

static I30GuidanceTrial trial;
static uint8_t music[I30_MIX_BLOCK_BYTES], speech[640];
static unsigned mode, calls, reentry_rejected;

static unsigned output(void *context, const uint8_t *pcm, size_t size)
{
    I30GuidanceTrial *t = context;
    ++calls;
    if (size != I30_MIX_BLOCK_BYTES || pcm[0] != 3U || pcm[1] != 0U) return 2;
    reentry_rejected = i30_trial_stop(t, 2U) == -1;
    return mode;
}

int exercise(void)
{
    size_t used;
    for (unsigned i = 0; i < sizeof(music); i += 2U) music[i] = 1;
    for (unsigned i = 0; i < sizeof(speech); i += 2U) speech[i] = 2;
    i30_trial_init(&trial);
    if (i30_trial_start(&trial, 0, 11) || i30_trial_start(&trial, 1, 22)) return 1;
    if (i30_trial_push(&trial, 0, 11, music, sizeof(music), &used) != 1 || used != sizeof(music)) return 2;
    if (i30_trial_push(&trial, 1, 22, speech, sizeof(speech), &used) != 1 || used != sizeof(speech)) return 3;
    if (i30_trial_push(&trial, 1, 22, speech, 2, &used) != 0 || used) return 4;
    mode = 1;
    if (i30_trial_render(&trial, output, &trial) || !reentry_rejected ||
        trial.queue.used[0] != sizeof(music) || trial.queue.used[1] != sizeof(music)) return 5;
    mode = 2;
    if (i30_trial_render(&trial, output, &trial) != -1 || trial.queue.used[1] != sizeof(music)) return 6;
    mode = 0;
    if (i30_trial_render(&trial, output, &trial) != 1 || calls != 3 ||
        trial.queue.used[0] || trial.queue.used[1]) return 7;
    if (i30_trial_push(&trial, 0, 11, music, sizeof(music), &used) != 1 ||
        i30_trial_push(&trial, 1, 22, speech, sizeof(speech), &used) != 1 ||
        i30_trial_stop(&trial, 2) || trial.queue.used[0] != sizeof(music) || trial.queue.used[1]) return 8;
    if (i30_trial_start(&trial, 1, 22) ||
        i30_trial_push(&trial, 1, 21, speech, 2, &used) != -1 || used ||
        i30_trial_push(&trial, 1, 22, speech, sizeof(speech), &used) != 1 ||
        i30_trial_stop(&trial, 3) || trial.queue.used[0] || trial.queue.used[1]) return 9;
    return 0;
}
