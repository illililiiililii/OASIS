/* Real settings dispatch and transactional 48 kHz queue, no device calls. */
#define exercise old_panel
#include "ce_panel61.c"
#undef exercise
#include "../src/ce/experiments/reverse_music.h"
#define OASIS_REVERSE_LEVEL
#include "../src/ce/experiments/ce_pcm_queue.h"

static I30PcmQueue q;
static int16_t stereo[1920],voice[1920],out[1920];
static Audio54 audio;
static O53Input in={.owner=5,.power=1,.route_known=1,.reverse=1,.safe_music=1};
static uint32_t tick=0xfffffffcU;
static unsigned gain(void)
{
    return reverse_music(&audio,in,read_route61(),++tick);
}

int exercise(void)
{
    uint64_t ticket,old;
    const uint8_t *view;
    i30_pcm_init(&q);
    q.attenuate_media=1;
    for(int i=0;i<1920;++i){
        stereo[i]=(i&1)?-12000:12000;
        voice[i]=(i&1)?-777:777;
    }
    if(gain()!=100 || !choose61(0))return 1;
    if(i30_pcm_push(&q,0,(uint8_t*)stereo,sizeof(stereo))!=1)return 2;
    for(int level=1;level<=4;level++){
        unsigned percent=gain();
        if(percent!=100-20*level)return 3;
        if(i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,0,&view,percent)!=1 ||
           view!=(uint8_t*)out)return 4;
        for(int i=0;i<1920;++i)if(out[i]!=stereo[i]*(int)percent/100)return 5;
        old=ticket;
        if(i30_pcm_finish(&q,ticket,0) || !choose61(1))return 6;
    }
    if(!choose61(0) || gain()!=0 || i30_pcm_push(&q,1,(uint8_t*)voice,1280)!=1)return 7;
    if(i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,2,&view,gain())!=1 ||
       view!=(uint8_t*)out || i30_pcm_finish(&q,old,1)!=-1)return 8;
    for(int i=0;i<1920;++i)if(out[i]!=(i<640?voice[i]:0))return 9;
    if(i30_pcm_finish(&q,ticket,0))return 10;
    in.warning=1;
    if(gain()!=100)return 11;
    in.warning=0;
    in.call=1;
    if(gain()!=100)return 12;
    in.call=0;
    in.safe_music=0;
    if(gain()!=100)return 13;
    in.safe_music=1;
    in.user_volume=1;
    if(gain()!=100)return 14;
    in.user_volume=0;
    if(gain()!=100)return 15;
    in.reverse=0;
    if(i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,2,&view,gain())!=1)return 16;
    for(int i=0;i<1920;++i)
        if(out[i]!=(i<640?stereo[i]/4+voice[i]:stereo[i]))return 17;
    if(i30_pcm_finish(&q,ticket,1) || q.used[0] || q.used[1])return 18;
    in.reverse=1;
    if(gain()!=0 || !choose61(0) || gain()!=100)return 19;
    if(i30_pcm_push(&q,0,(uint8_t*)stereo,sizeof(stereo))!=1 ||
       i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,0,&view,101)!=-1 ||
       i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,0,&view,gain())!=1 ||
       view!=q.pcm[0] || i30_pcm_stop(&q,3) || i30_pcm_finish(&q,ticket,1)!=-1)return 20;
    if(!choose61(0) || gain()!=80)return 21;
    /* Do not treat a failed or corrupt preference read as attenuation.
     * A full isolated guide remains borrowed even at zero music gain. */
    U remembered=value;
    value=0x61310003;
    if(gain()!=100)return 24;
    value=remembered;
    if(gain()!=80 || i30_pcm_push(&q,1,(uint8_t*)voice,sizeof(voice))!=1 ||
       i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,0,&view,0)!=1 ||
       view!=q.pcm[1] || i30_pcm_finish(&q,ticket,1))return 25;
    in.route_known=0;
    if(gain()!=100)return 26;
    in.route_known=1;
    in.owner=6;
    if(gain()!=100)return 22;
    value=0x61310003;
    if(gain()!=100)return 23;
    return 0;
}
