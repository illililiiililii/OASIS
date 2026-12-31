/* No device sink. Check the first music block before and after refusal. */
#define OASIS_REVERSE_LEVEL
#include "../src/ce/experiments/ce_pcm_queue.h"
#include "../src/ce/experiments/startup_music.h"
#include "../src/ce/experiments/reverse_music.h"

static I30PcmQueue q;
static int16_t music[1920],nav[1920],out[1920];

int exercise(void)
{
    _Static_assert(sizeof(StartupMusic)==12,"bounded ACC memory");
    O53Input in={.power=1,.owner=9,.safe_music=1,.route_known=1};
    StartupMusic s={0};
    Audio54 a={0};
    uint64_t ticket,stale;
    const uint8_t *view;
    i30_pcm_init(&q);
    q.attenuate_media=1;
    for(int i=0;i<1920;++i){
        music[i]=(i&1)?-12000:12000;
        nav[i]=(i&1)?-901:901;
    }
    if(startup_gain(&s,1,in,1,100)!=100 || startup_arm(&s,0,1,1,30) ||
       startup_arm(&s,1,0,1,30) || startup_arm(&s,1,1,1,30) ||
       startup_arm(&s,2,1,0,30) || startup_arm(&s,3,1,1,101))return 1;
    if(!startup_arm(&s,4,1,1,40) || startup_arm(&s,4,1,1,100) ||
       startup_gain(&s,4,in,0,100)!=100 || s.owner)return 2;
    if(i30_pcm_push(&q,1,(uint8_t*)nav,sizeof(nav))!=1 ||
       i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,0,&view,
          startup_gain(&s,4,in,0,100))!=1 || view!=q.pcm[1] ||
       i30_pcm_finish(&q,ticket,1) || s.owner)return 3;
    if(i30_pcm_push(&q,0,(uint8_t*)music,sizeof(music))!=1 ||
       i30_pcm_push(&q,1,(uint8_t*)nav,1280)!=1)return 4;
    for(int pass=0;pass<3;++pass){
        in.reverse=pass==1;
        in.user_volume=pass==2;
        unsigned gain=startup_gain(&s,4,in,1,reverse_music(&a,in,13,pass+1));
        if(gain!=(pass==0 ? 40 : pass==1 ? 20 : 100))return 5;
        if(i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,2,&view,gain)!=1 ||
           view!=(uint8_t*)out)return 6;
        if(pass && i30_pcm_finish(&q,stale,1)!=-1)return 7;
        for(int i=0;i<1920;++i){
            int expected=i<640 ? (music[i]/4)*(int)gain/100+nav[i] : music[i]*(int)gain/100;
            if(out[i]!=expected)return 8;
        }
        stale=ticket;
        if(i30_pcm_finish(&q,ticket,pass==2))return 9;
    }
    in.user_volume=0;
    if(q.used[0] || q.used[1] || s.armed || startup_arm(&s,4,1,1,40) ||
       startup_gain(&s,4,in,1,100)!=100)return 10;
    for(unsigned i=0;i<8;++i){
        uint32_t id=5+i;
        O53Input bad=in;
        if(!startup_arm(&s,id,1,1,30) || startup_gain(&s,id,in,1,10)!=10)return 11;
        switch(i){
        case 0:bad.power=0;break;
        case 1:bad.owner=10;break;
        case 2:bad.user_volume=1;break;
        case 3:bad.safe_music=0;break;
        case 4:bad.route_known=0;break;
        case 5:bad.bt=1;break;
        case 6:bad.owner=0;break;
        case 7:bad.safe_music=2;break;
        }
        if(startup_gain(&s,id,bad,1,100)!=100 || s.armed ||
           startup_gain(&s,id,in,1,100)!=100)return 12+i;
    }
    /* A guide-only callback can be the sole observation of a route
     * change between music blocks. Do not revive a retired choice. */
    for(unsigned limit=0;limit<=40;limit+=40)for(unsigned i=0;i<5;i++){
        s=(StartupMusic){0};
        O53Input lost=in;
        if(i==0)lost.route_known=0;
        if(i==1)lost.safe_music=0;
        if(i==2)lost.bt=1;
        if(i==3)lost.route_known=2;
        if(i==4)lost.safe_music=2;
        if(!startup_arm(&s,1,1,1,limit) ||
           startup_gain(&s,1,lost,0,100)!=100 || s.owner || !s.armed ||
           startup_gain(&s,1,in,1,100)!=limit || s.owner!=in.owner)return 30+i;
        if(startup_gain(&s,1,lost,0,100)!=100 || s.armed ||
           startup_gain(&s,1,in,1,100)!=100 || startup_arm(&s,1,1,1,limit))return 35+i;
        if(!startup_arm(&s,2,1,1,limit) || startup_gain(&s,2,in,1,100)!=limit)return 40+i;
    }
    s=(StartupMusic){.ignition=0xfffffffeU};
    if(!startup_arm(&s,1,1,1,0) || startup_arm(&s,0xffffffffU,1,1,80) ||
       startup_gain(&s,1,in,1,100)!=0)return 20;
    /* A voice-only block must neither inherit mute nor unmute music.
     * This test only grants authority over the separate PCM music stream. */
    in.warning=1;
    if(startup_gain(&s,1,in,0,100)!=100 || startup_gain(&s,1,in,1,100)!=0)return 24;
    in.warning=0;
    in.call=1;
    if(startup_gain(&s,1,in,0,100)!=100 || startup_gain(&s,1,in,1,100)!=0)return 25;
    in.call=0;
    if(i30_pcm_push(&q,0,(uint8_t*)music,sizeof(music))!=1 ||
       i30_pcm_push(&q,1,(uint8_t*)nav,1280)!=1 ||
       i30_pcm_prepare_level(&q,(uint8_t*)out,sizeof(out),&ticket,2,&view,
          startup_gain(&s,1,in,1,100))!=1 || view!=(uint8_t*)out)return 21;
    for(int i=0;i<1920;++i)if(out[i]!=(i<640?nav[i]:0))return 22;
    if(i30_pcm_stop(&q,3) || i30_pcm_finish(&q,ticket,1)!=-1)return 23;
    if(startup_gain(&s,2,in,1,90)!=90 || s.armed ||
       !startup_arm(&s,2,1,1,40) || startup_gain(&s,2,in,1,101)!=101 || s.armed ||
       !startup_arm(&s,3,1,1,0) || startup_gain(&s,3,in,2,100)!=100 || s.armed)return 26;
    return 0;
}
