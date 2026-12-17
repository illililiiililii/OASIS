#include "../src/ce/experiments/ce_guidance_channels.h"
static I30TrialChannels c;
static const uint8_t voice[2] = {2, 0}, music[4] = {7, 0, 8, 0};
static unsigned calls, mode, valid;
static int ack(void *ctx, unsigned stream, uint32_t session)
{ (void)ctx; (void)stream; (void)session; return 1; }
static unsigned output(void *ctx, const uint8_t *pcm, size_t bytes)
{
    (void)ctx; ++calls;
    valid = bytes == 3840;
    for (unsigned i = 0; i < bytes; i += 2U)
        if (pcm[i] != (i < 12 ? 2U : 0U) || pcm[i + 1U]) valid = 0;
    if (i30_trial_channels_stop(&c, 3U) != -1) valid = 0;
    return mode;
}
int exercise(void)
{
    i30_trial_channels_init(&c);
    if (i30_trial_channels_start(&c, 0, 1) || i30_trial_channels_start(&c, 1, 2) ||
        i30_trial_channels_receive(&c, 0, 1, music, sizeof(music)) ||
        i30_trial_channels_receive(&c, 1, 2, voice, sizeof(voice)) ||
        i30_trial_channels_pump(&c, 0, ack, 0) != 1 ||
        i30_trial_channels_pump(&c, 1, ack, 0) != 1 ||
        i30_trial_channels_arm_tail(&c, 2, 100) ||
        i30_trial_channels_arm_tail(&c, 2, 0) != -1) return 1;
    if (i30_trial_channels_render_tail(&c, 99, output, 0) || calls) return 2;
    mode = 1;
    if (i30_trial_channels_render_tail(&c, 100, output, 0) || calls != 1 || !valid ||
        c.audio.queue.used[0] != 4 || c.audio.queue.used[1] != 12 || c.tail_deadline != 100) return 3;
    if (i30_trial_channels_render_tail(&c, 99, output, 0) || calls != 1 ||
        c.audio.queue.used[0] != 4 || c.audio.queue.used[1] != 12) return 7;
    mode = 2;
    if (i30_trial_channels_render_tail(&c, 101, output, 0) != -1 || calls != 2 || !valid ||
        c.audio.queue.used[0] != 4 || c.audio.queue.used[1] != 12) return 4;
    mode = 0;
    if (i30_trial_channels_render_tail(&c, 102, output, 0) != 1 || calls != 3 || !valid ||
        c.audio.queue.used[0] != 4 || c.audio.queue.used[1] || c.tail_armed) return 5;
    if (i30_trial_channels_receive(&c, 1, 2, voice, sizeof(voice)) ||
        i30_trial_channels_pump(&c, 1, ack, 0) != 1 || i30_trial_channels_arm_tail(&c, 2, 100) ||
        i30_trial_channels_stop(&c, 3) || c.tail_armed || c.tail_deadline ||
        i30_trial_channels_start(&c, 1, 2) || i30_trial_channels_receive(&c, 1, 2, voice, sizeof(voice)) ||
        i30_trial_channels_pump(&c, 1, ack, 0) != 1 ||
        i30_trial_channels_render_tail(&c, 103, output, 0) || calls != 3) return 6;
    return 0;
}
