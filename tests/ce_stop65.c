/* Exercise the actual compact ring with the two observed trailing slot
 * configurations. These are synthetic packets, not a phone waveform. */
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_MEDIA_BURST 1
#define OASIS_COMPACT54 1
#define OASIS_LC50 1
#define OASIS_PROMPT59 1
#include "../src/ce/experiments/ce_guidance_channels.h"

static I30TrialChannels ring;
static unsigned credits;
static int credit(void *ctx, unsigned stream, uint32_t session)
{
    if(stream || session!=51 || !ring.audio.output_in_progress) return 0;
    ++credits;
    return 1;
}
static unsigned render(void *ctx,const uint8_t *pcm,size_t bytes)
{
    return bytes==3840 ? 0 : 2;
}

int exercise(void)
{
    for(unsigned tail=3;tail<=8;tail+=5){
        credits=0;
        i30_trial_channels_init(&ring);
        if(i30_trial_channels_start(&ring,0,51) ||
           i30_trial_channels_start(&ring,1,70)) return 1;
        for(unsigned i=0;i<4;++i){
            if(i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[i],4096)) return 2;
        }
        if(i30_trial_channels_pump(&ring,0,credit,0)!=0 || credits ||
           i30_trial_channels_render(&ring,render,0)!=1 ||
           i30_trial_channels_pump(&ring,0,credit,0)!=1 || credits!=1) return 3;
        for(unsigned i=4;i<=tail;++i){
            if(i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[i%8],4096)) return 4;
        }
        if(ring.media_head!=1 || ring.pending[0]!=tail || credits!=1) return 5;
        if(tail==8 && i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[1],4096)!=-1)
            return 6;
        if(i30_trial_channels_stop(&ring,1) || ring.pending[0] || ring.media_head ||
           ring.audio.queue.used[0] || ring.offset[0] || ring.length[0] ||
           !ring.audio.streaming[1] || ring.audio.session[1]!=70 || credits!=1) return 7;
        if(i30_trial_channels_start(&ring,0,52) ||
           i30_trial_channels_receive(&ring,0,51,(uint8_t *)ring.decoded[0],4096)!=-1 ||
           i30_trial_channels_receive(&ring,0,52,(uint8_t *)ring.decoded[0],4096) ||
           ring.pending[0]!=1 || credits!=1 || i30_trial_channels_stop(&ring,3)) return 8;
    }
    return 0;
}
