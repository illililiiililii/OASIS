/* Header and ownership tests only. No audio samples, decoder or firmware. */
#include <stdint.h>
#define OASIS_LC78
#define I30_TRIAL_PACKET_MAX 16384u
#include "../src/ce/experiments/ce_aac50.h"

static void unit(uint8_t *p,unsigned size,int crc){
    p[0]=0xff;
    p[1]=crc?0xf0:0xf1;
    p[2]=0x4c;
    p[3]=0x80|(size>>11);
    p[4]=size>>3;
    p[5]=size<<5;
    p[6]=0;
}
int exercise(void){
    uint32_t packet[410];
    uint8_t *p=(uint8_t *)packet;
    for(int crc=0;crc<2;++crc){
        unsigned head=crc?9:7;
        unsigned n=1536+head;
        unit(p+10,n,crc);
        if(!owned78(p,p,n+10))return 1;
        if(owned78(0,p,n+10)||owned78(p+2,p,n+10)||owned78(p,p,n+9))return 2;
        unit(p+10,n+1,crc);
        if(owned78(p,p,n+11))return 3;
        unit(p+10,head,crc);
        if(owned78(p,p,head+10))return 4;
        unit(p+10,head+1,crc);
        if(!owned78(p,p,head+11))return 5;
        unit(p+11+head,head+1,crc);
        if(owned78(p,p,12+head*2))return 6;
        unit(p+11,n,crc);
        if(owned78(p+1,p+1,n+10))return 7;
    }
    if(owned78(0,0,100)||owned78(p,p,0xffffffff))return 8;
    return 0;
}
