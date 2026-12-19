/* The phone can deliver two 8 KiB PCM payloads before the first credit. */
#define OASIS_MEDIA_BURST 1
#include "../src/ce/experiments/ce_guidance_channels.h"

static I30TrialChannels c;
static uint8_t data[8192];
static unsigned sent, credited, rendered, bad;

static int receive_packet(void)
{
    for (unsigned i = 0; i < sizeof(data); ++i) data[i] = (uint8_t)(sent + 1);
    if (i30_trial_channels_receive(&c, 0, 17, data, sizeof(data))) return -1;
    ++sent;
    return 0;
}

static int credit(void *ctx, unsigned stream, uint32_t session)
{
    (void)ctx;
    if (stream || session != 17 || c.offset[0] != sizeof(data)) return 0;
    ++credited;
    return 1;
}

static unsigned write_block(void *ctx, const uint8_t *buf, size_t n)
{
    (void)ctx;
    /* Borrowed only for the duration of write(). Reject the first call
     * and check that the same bytes survive until acceptance. */
    static int busy = 1;
    if (buf != c.audio.queue.pcm[0] || !c.audio.queue.active ||
        !c.audio.output_in_progress || n != I30_MIX_BLOCK_BYTES) ++bad;
    if (busy) { busy = 0; return 1; }
    for (size_t i = 0; i < n; ++i)
        if (buf[i] != 1 + (rendered + i) / sizeof(data)) ++bad;
    rendered += n;
    return 0;
}

int exercise(void)
{
    i30_trial_channels_init(&c);
    if (i30_trial_channels_start(&c, 0, 17)) return 1;
    while (sent < 4) if (receive_packet()) return 2;
    if (!receive_packet() || c.pending[0] != 4 || credited) return 3;
    while (c.pending[0]) {
        if (i30_trial_channels_pump(&c, 0, credit, 0) < 0) return 4;
        if (sent < 15 && c.pending[0] < 4 && receive_packet()) return 5;
        if (c.audio.queue.used[0] == I30_MIX_BLOCK_BYTES) {
            if (!rendered && (i30_trial_channels_render(&c, write_block, 0) != 0 ||
                c.audio.queue.used[0] != I30_MIX_BLOCK_BYTES)) return 10;
            if (i30_trial_channels_render(&c, write_block, 0) != 1) return 6;
        }
    }
    if (credited != 15 || rendered != 15 * sizeof(data) || bad) return 7;
    if (receive_packet() || receive_packet() || i30_trial_channels_stop(&c, 1) ||
        c.pending[0] || c.offset[0] || c.length[0] || c.media_head) return 8;
    if (i30_trial_channels_start(&c, 0, 18) || !receive_packet() ||
        i30_trial_channels_receive(&c, 0, 18, data, 12) ||
        i30_trial_channels_pump(&c, 0, credit, 0) != -1 || !c.ack_failed) return 9;
    return 0;
}
