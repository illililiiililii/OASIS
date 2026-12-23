/* Real Home & Other touch dispatch math, no device APIs used. */
#define OASIS_HOME54
#define OASIS_HOME55
#define OASIS_HOME56
#define OASIS_HOME58
#define OASIS_HOME59
#define OASIS_HOME60
#define OASIS_HOME61
#define OASIS_HOME62
#define OASIS_NATIVE55
#define OASIS_SETTINGS63
#define I30_NATIVE_CLOCK
#include "../src/ce/gd13my_home.c"

HomeState home_state;
Settings55 settings55;
#define HIT(x,y) hit55(((y)<<16)|(x))
int exercise(void){
    if(convenience63.units!=5 || convenience63.text[5] || open63.units!=2 || open63.text[2])return 15;
    if(sizeof(Caption63)!=0x804 || ((uintptr_t)&convenience63&3) || ((uintptr_t)&open63&3))return 16;
    if(enabled(STARTUP_ACTION-1) || hit_shortcut(140,29) || hit_shortcut(532,29))return 1;
    if(hit_shortcut(650,30)!=AA_ACTION || hit_shortcut(425,31)!=LINK58)return 2;
    settings55.shortcut=2;
    if(hit_shortcut(426,30))return 3;
    home_state.settings_open=5;
    if(hit_shortcut(426,30)!=LINK58 || hit_shortcut(567,177) || hit_shortcut(550,112))return 4;
    home_state.settings_open=START63;
    for(int i=0;i<4;i++){
        int left=24+i*190, top=148+i*64;
        if(HIT(left,78)!=FIRST_TAB63+i || HIT(left+181,135)!=FIRST_TAB63+i ||
           HIT(left+182,109) || HIT(left,136))return 5;
        if(HIT(24,top)!=i+1 || HIT(775,top+59)!=i+1 || HIT(776,top) || HIT(24,top+60))return 6;
    }
    if(HIT(550,440) || HIT(600,39) || HIT(720,34)!=6)return 7;
    home_state.settings_open=PANEL61_AUDIO;
    if(HIT(555,241))return 8;
    settings55.routing61=1;
    if(HIT(555,241)!=2)return 9;
    home_state.settings_open=REVIEW63;
    if(HIT(245,169))return 10;
    settings55.status=USB55_PREVIEW;
    if(HIT(245,169)!=1 || HIT(550,440))return 11;
    settings55.data.attenuation=40;
    if(HIT(550,440)!=5)return 12;
    home_state.settings_open=PANEL61_IMPORT;
    if(HIT(400,171) || HIT(400,365)!=4)return 13;
    settings55.thread=(H)1;
    if(HIT(400,365) || HIT(700,41)!=6)return 14;
    return 0;
}
