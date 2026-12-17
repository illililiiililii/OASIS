#include "../src/ce/experiments/ce_guidance_channels.h"
static I30TrialChannels c;
static uint8_t music[7680], guide[640];
static unsigned acks[2], reject_ack, writes;
static int ack(void *unused, unsigned stream, uint32_t session)
{
    (void)unused;
    if (session != (stream ? 22U : 11U) || i30_trial_channels_stop(&c, 3U) != -1) return 0;
    ++acks[stream];
    return reject_ack == 1 ? 0 : reject_ack == 2 ? 2 : 1;
}
static unsigned write_output(void *unused, const uint8_t *pcm, size_t len)
{
    (void)unused; (void)pcm;
    if (len != I30_MIX_BLOCK_BYTES) return 2;
    ++writes;
    return 0;
}
int exercise(void)
{
    i30_trial_channels_init(&c);
    if (i30_trial_channels_start(&c, 0, 11) || i30_trial_channels_start(&c, 1, 22)) return 1;
    if (i30_trial_channels_receive(&c, 0, 11, music, sizeof(music)) ||
        i30_trial_channels_receive(&c, 1, 22, guide, sizeof(guide))) return 2;
    if (i30_trial_channels_pump(&c, 0, ack, 0) || acks[0] || c.offset[0] != 3840 ||
        i30_trial_channels_pump(&c, 0, ack, 0) || acks[0]) return 3;
    if (i30_trial_channels_pump(&c, 1, ack, 0) != 1 || acks[1] != 1) return 4;
    if (i30_trial_channels_render(&c, write_output, 0) != 1 || writes != 1 ||
        i30_trial_channels_pump(&c, 0, ack, 0) != 1 || acks[0] != 1) return 5;
    if (i30_trial_channels_receive(&c, 1, 22, guide, sizeof(guide)) ||
        i30_trial_channels_stop(&c, 2) || c.pending[1] || c.audio.queue.used[0] != 3840 ||
        i30_trial_channels_start(&c, 1, 22) ||
        i30_trial_channels_receive(&c, 1, 22, guide, sizeof(guide)) ||
        i30_trial_channels_pump(&c, 1, ack, 0) != 1 || acks[1] != 2) return 6;
    if (i30_trial_channels_render(&c, write_output, 0) != 1 ||
        i30_trial_channels_receive(&c, 0, 11, music, 4)) return 7;
    reject_ack = 1;
    if (i30_trial_channels_pump(&c, 0, ack, 0) != -1 || !c.ack_failed ||
        i30_trial_channels_pump(&c, 0, ack, 0) != -1 || acks[0] != 2 ||
        i30_trial_channels_render(&c, write_output, 0) != -1 ||
        i30_trial_render(&c.audio, write_output, 0) != -1 || writes != 2) return 8;
    if (i30_trial_channels_stop(&c, 3) || c.audio.queue.used[0] ||
        c.pending[0] || i30_trial_channels_start(&c, 0, 11) != -1) return 9;
    i30_trial_channels_init(&c);
    reject_ack = 2;
    if (i30_trial_channels_start(&c, 0, 11) ||
        i30_trial_channels_receive(&c, 0, 11, music, 4) ||
        i30_trial_channels_pump(&c, 0, ack, 0) != -1 || !c.ack_failed ||
        i30_trial_channels_render(&c, write_output, 0) != -1 || writes != 2) return 10;
    i30_trial_channels_init(&c);
    reject_ack = 0;
    if (i30_trial_channels_start(&c, 1, 22) ||
        i30_trial_channels_receive(&c, 1, 22, guide, 2) ||
        i30_trial_channels_pump(&c, 1, ack, 0) != 1 || c.audio.queue.used[1] != 12 ||
        i30_trial_channels_render(&c, write_output, 0) != 0 || writes != 2) return 11;
    return 0;
}
