/* OASIS 65 duo65d job 7: relative guest counter, no payload recorded.
 * First IN waits 11,73,139,270; worker returns at 209. */
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_MEDIA_BURST 1
#define OASIS_COMPACT54 1
#define OASIS_LC50 1
#define OASIS_WORK65 1
#define OASIS_PUMP65 1
#include "../src/ce/experiments/ce_guidance_channels.h"

typedef struct {
    unsigned pending,slot,session,done,start,bytes;
    int16_t *output;
    int result;
} Decode65;
enum { STREAMING=2 };
typedef struct {
    Decode65 *aac65;
    I30TrialChannels *shared_audio;
    struct { int active; } lc;
    unsigned audio_state,audio_focused,audio_output,audio_session;
} Projection;
static unsigned tick,signals,posts,waits,bad;
static unsigned GetTickCount(void){return tick*1000U/32768U;}
static unsigned WaitForSingleObject(unsigned event,unsigned ms)
{
    if(event!=5 || ms) ++bad;
    ++waits;
    if(tick<209 || signals) return 258;
    ++signals;
    return 0;
}
static void o50(unsigned kind,unsigned ch,unsigned slot,unsigned pending)
{
    if(kind==84){
        if(ch!=4 || slot!=2 || pending!=3 || tick!=270) ++bad;
        ++posts;
    }
}
#include "../src/ce/experiments/publish66.h"
static I30TrialChannels c;
int exercise(void)
{
    i30_trial_channels_init(&c);
    if(i30_trial_channels_start(&c,0,39))return 1;
    for(unsigned i=0;i<2;i++)
        if(i30_trial_channels_receive(&c,0,39,(const uint8_t*)c.decoded[i],4096))return 2;
    Decode65 j={1,2,39,5,0,1382,c.decoded[2],4096};
    Projection p={&j,&c,{1},STREAMING,1,1,39};
    p.audio_session=40;
    if(publish66(&p) || waits)return 3;
    p.audio_session=39;
    p.audio_focused=0;
    if(publish66(&p) || waits)return 4;
    p.audio_focused=1;
    j.slot=8;
    if(publish66(&p) || waits)return 5;
    j.slot=2;
    const unsigned samples[]={11,73,139,270,630,932,991,1056,1189,1703};
    for(unsigned i=0;i<sizeof(samples)/sizeof(samples[0]);i++){
        tick=samples[i];
        if(!publish66(&p) || posts!=(i>=3) || j.pending!=(i<3) ||
           c.pending[0]!=2+posts || c.audio.queue.used[0] || c.media_head)return 6;
    }
    if(signals!=1 || waits!=4 || posts!=1 || bad)return 7;
    j.pending=1;j.slot=3;j.output=c.decoded[3];tick=8200;
    if(publish66(&p) || c.pending[0]!=3)return 8;
    signals=0;j.result=-1;
    if(publish66(&p) || c.pending[0]!=3 || posts!=1)return 9;
    return 0;
}
