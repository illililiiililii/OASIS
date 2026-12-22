/* One hour of sample order, busy retries and credit accounting. No wall-clock pacing. */
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_MEDIA_BURST 1
#define OASIS_COMPACT54 1
#define OASIS_LC50 1
#include "../src/ce/experiments/ce_guidance_channels.h"
static I30TrialChannels ring;
static unsigned credits, committed, retry;
static int credit(void *ctx, unsigned stream, uint32_t session)
{
    if (stream || session!=51 || !ring.audio.output_in_progress) return 0;
    ++credits;
    return 1;
}

static unsigned render(void *ctx, const uint8_t *pcm, size_t bytes)
{
    if (bytes!=3840) return 2;
    for (unsigned i=0; i<bytes; i+=2) {
        unsigned expected=(committed+i)/4096;
        if (pcm[i]!=(uint8_t)expected || pcm[i+1]!=(uint8_t)(expected>>8)) return 2;
    }
    if (!retry && !(committed%65536)) {
        retry=1;
        return 1;
    }
    retry=0;
    committed+=bytes;
    return 0;
}

int exercise(void)
{
    const unsigned total=168750; /* 48 kHz stereo, 1024 samples per AU */
    unsigned submitted=0;
    i30_trial_channels_init(&ring);
    if (i30_trial_channels_start(&ring,0,51)) return 1;
    while (ring.pending[0] || submitted<total) {
        while (ring.pending[0]<MUSIC_DEPTH && submitted<total) {
            int16_t *slot=ring.decoded[(ring.media_head+ring.pending[0])%MUSIC_DEPTH];
            for (unsigned i=0;i<2048;++i) slot[i]=(int16_t)submitted;
            if (i30_trial_channels_receive(&ring,0,51,(uint8_t *)slot,4096)) return 2;
            ++submitted;
        }
        if (ring.pending[0]==MUSIC_DEPTH &&
            i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[ring.media_head],4096)!=-1)
            return 3;
        if (i30_trial_channels_pump(&ring,0,credit,0)<0 || submitted-credits!=ring.pending[0]) return 4;
        int result=i30_trial_channels_render(&ring,render,0);
        if (result<0 || (retry && (result || i30_trial_channels_render(&ring,render,0)!=1))) return 5;
    }
    if (credits!=total || committed!=total*4096 || ring.audio.queue.used[0] || ring.media_head) return 6;
    if (i30_trial_channels_stop(&ring,3) || i30_trial_channels_start(&ring,0,52) ||
        i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[0],4096)!=-1) return 7;
    return i30_trial_channels_stop(&ring,3);
}
