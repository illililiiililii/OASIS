/* Query may start a driver. Never open a stream or change the mixer. */
#include "gate.h"
typedef struct {
    uint16_t mid,pid;
    U version;
    W name[32];
    U formats;
    uint16_t channels,reserved;
    U support;
} Caps;
_Static_assert(sizeof(Caps)==84,"CE WAVEOUTCAPS");
extern U waveOutGetNumDevs(void);
extern U waveOutGetDevCaps(U,Caps*,U);
int inspect_gate(void){
    sync_log("BEFORE_WAVE_COUNT");
    U count=waveOutGetNumDevs();
    str("WAVE");key("devices",count);end();
    if(!count || count>16)return 1;
    for(U i=0;i<count;i++){
        Caps caps={0};
        sync_log("BEFORE_WAVE_CAPS");
        U rc=waveOutGetDevCaps(i,&caps,sizeof(caps));
        str("CAPS");key("index",i);key("rc",rc);
        if(rc){end();return 1;}
        str(" ");wide(caps.name,32);key("channels",caps.channels);
        key("formats",caps.formats);key("support",caps.support);end();
    }
    return 0;
}
