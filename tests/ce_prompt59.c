/* Same authenticated 2,048-byte prompt burst as returnD, with synthetic PCM. */
#define OASIS_DEV48 1
#define OASIS_DEV49 1
#define OASIS_MEDIA_BURST 1
#define OASIS_COMPACT54 1
#define OASIS_LC50 1
#define OASIS_A009 1
#include "../src/ce/experiments/ce_guidance_channels.h"

static I30TrialChannels c;
static uint8_t target[16384], *rx[2];
static unsigned submitted, delivered, credits, fail;
static int push(unsigned n)
{
    for (unsigned i=0;i<n;i+=2) {
        unsigned v=(submitted+i)/2;
        rx[1][10+i]=(uint8_t)v;
        rx[1][11+i]=(uint8_t)(v>>8);
    }
    int rc=i30_trial_channels_receive(&c,1,37,rx[1]+10,n);
    if (!rc) submitted+=n;
    return rc;
}
static int ack(void *arg,unsigned stream,uint32_t id)
{
    if (stream!=1 || id!=37 || !c.audio.output_in_progress) return 0;
    ++credits;
    return !fail;
}
static unsigned render(void *arg,const uint8_t *pcm,size_t n)
{
    if (n!=3840) return 2;
    /* Every third stereo pair must match the next 16 kHz source sample. */
    for (unsigned i=8;i<n;i+=12) {
        for (unsigned j=i;j<i+4;j+=2)
            if ((pcm[j]|(pcm[j+1]<<8))!=delivered) return 2;
        ++delivered;
    }
    return 0;
}
int exercise(void)
{
    i30_trial_channels_init(&c);
    c.receiving=rx;
    rx[1]=target;
    if (i30_trial_channels_start(&c,1,37)) return 1;
    if (push(2048) || i30_trial_channels_pump(&c,1,ack,0) || credits ||
        c.pending[1]!=1 || c.offset[1]!=640) return 2;
#ifdef OASIS_PROMPT59
    if (push(2048) || c.pending[1]!=2 || credits) return 3;
    for (unsigned i=2;i<8;i++) if (push(2048)) return 4;
    if (push(2048)!=-1 || c.guide_bytes!=16384 || c.pending[1]!=8) return 5;
    for (unsigned i=0;i<100 && c.pending[1];++i) {
        if (c.audio.queue.used[1]==3840 && i30_trial_channels_render(&c,render,0)!=1) return 6;
        if (i30_trial_channels_pump(&c,1,ack,0)<0) return 7;
        if (submitted<20480 && c.pending[1]<8 && push(2048)) return 8;
    }
    if (i30_trial_channels_render(&c,render,0)!=1 || credits!=10 || delivered!=10240 ||
        c.guide_bytes || rx[1]!=target) return 9;
    /* Split a single message at a non-packet-aligned ring wrap. */
    if (push(12480) || push(2048) || push(192)) return 13;
    for (unsigned i=0;i<50 && c.pending[1];++i) {
        if (i30_trial_channels_pump(&c,1,ack,0)<0) return 14;
        if (c.audio.queue.used[1]==3840 && i30_trial_channels_render(&c,render,0)!=1) return 15;
    }
    if (delivered!=17600 || credits!=13 || c.guide_bytes) return 16;
    if (push(2048) || push(2048) || i30_trial_channels_stop(&c,2) ||
        c.pending[1] || c.guide_bytes || c.guide_pos || c.guide_head) return 10;
    if (i30_trial_channels_start(&c,1,37) || push(640)) return 11;
    fail=1;
    if (i30_trial_channels_pump(&c,1,ack,0)!=-1 ||
        i30_trial_channels_pump(&c,1,ack,0)!=-1 || credits!=14) return 12;
#else
    if (push(2048)!=-1 || c.pending[1]!=1 || credits) return 3;
#endif
    return 0;
}
