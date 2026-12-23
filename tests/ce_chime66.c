#include "../src/ce/experiments/chime66.h"
static int16_t samples[2*C66_FRAMES];
int exercise(void){
    Cycle66 s={0};
    unsigned wait=123;
    uint32_t tick=0;
    uint8_t count=0;
    for(int i=0;i<6;i++)if(tap66(&tick,&count,200*i,1))return 1;
    if(tap66(&tick,&count,3500,1)||count!=1)return 2;
    if(tap66(&tick,&count,3510,0)||count)return 3;
    for(unsigned i=0;i<7;i++)
        if(tap66(&tick,&count,0xffffff00u+120*i,1)!=(i==6))return 4;
    if(cue66(&s,1,1,7,1,&wait)||wait||cue66(&s,1,0,0,1,&wait))return 5;
    if(cue66(&s,1,0,7,1,&wait)||cue66(&s,1,1,7,0,&wait)||wait||
       cue66(&s,1,1,7,1,&wait))return 6;
    if(!cue66(&s,2,0,7,1,&wait)||wait||!cue66(&s,2,1,7,1,&wait)||wait!=600)return 7;
    if(cue66(&s,2,1,7,1,&wait)||wait||cue66(&s,1,0,7,1,&wait))return 8;
    if(cue66(&s,3,0,2,1,&wait)||!cue66(&s,3,1,2,1,&wait)||wait)return 9;
    unsigned hashes[4];
    for(unsigned k=0;k<4;k++){
        render66(samples,48+8*(k>>1),k&1);
        unsigned h=0,peak=0;
        for(int i=0;i<C66_FRAMES;i++){
            int x=samples[2*i];
            if(x!=samples[2*i+1] || x>7000 || x< -7000)return 10;
            h=h*31u+(unsigned)x;
            if(x>0 && (unsigned)x>peak)peak=x;
        }
        if(peak<2000 || samples[0] || samples[C66_FRAMES*2-1])return 11;
        for(unsigned j=0;j<k;j++)if(h==hashes[j])return 12;
        hashes[k]=h;
    }
    return 0;
}
