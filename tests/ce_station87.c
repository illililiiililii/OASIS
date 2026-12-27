/* Reuse the actual Home range filter and settings formatter. */
#include "../src/ce/gd13my_home_radio.h"
#include "../src/ce/experiments/tuner87.h"
enum { SEEN63=1U<<22, RADIO63=1U<<23 };
#include "../src/ce/experiments/station87.h"

static int check(unsigned value,const CE_WCHAR *expect){
    CE_WCHAR text[STATION87_CAPACITY+1];
    text[STATION87_CAPACITY]=0x5555;
    unsigned av=pack_tuner87(value)|SEEN63|RADIO63|HOME_AV_MUTED|HOME_AV_CAN_OPEN;
    if(station87(av,text)!=!!expect || text[STATION87_CAPACITY]!=0x5555)return 1;
    if(!expect)return text[0]!=0;
    for(unsigned i=0;i<STATION87_CAPACITY;i++){
        if(text[i]!=expect[i])return 2;
        if(!text[i])return 0;
    }
    return 3;
}

int exercise(void){
    if(check((0x81U<<16)|9450,L"FM1 94.5 MHz") ||
       check((0x82U<<16)|10800,L"FM2 108.0 MHz") ||
       check((0x81U<<16)|8750,L"FM1 87.5 MHz") ||
       check((0x3f82U<<16)|10005,L"FM2 100.05 MHz") ||
       check((0x71U<<16)|500,L"AM 500 kHz") || check((0x71U<<16)|1800,L"AM 1800 kHz"))return 1;
    if(check(0,0)||check((0x71U<<16)|1801,0)||check((0x81U<<16)|8749,0)||
       check((0x82U<<16)|10801,0)||check((0x83U<<16)|9450,0))return 2;
    CE_WCHAR text[STATION87_CAPACITY];
    if(station87(HOME_AV_USB|pack_tuner87((0x81U<<16)|9450),text))return 3;
    unsigned last=0;
    for(unsigned b=0;b<3;b++){
        for(unsigned f=b?8750:500;f<=(b?10800:1800);f++){
            unsigned n=pack_tuner87(((b?0x80U+b:0x71U)<<16)|f);
            unsigned id=(n>>24)|(((n>>11)&63U)<<8);
            if((n&~0xff01f800U)||id<=last||!station87(n|RADIO63,text))return 4;
            last=id;
        }
    }
    return 0;
}
