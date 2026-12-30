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
#ifdef OASIS_MEDIA77
static U events,opens,closes,race,reads80;
CE_HANDLE CreateEventW(void *a,int b,int c,const CE_WCHAR *name){
    opens++;
#ifdef OASIS_ROUTE96_VIEW
    if(name[6]=='9')return (H)(name[14]=='U'?64:name[16]?128:32);
#endif
    /* OASIS.61.Service, SW, DSP and OASIS.77.Monitor, Wave */
    return (H)(name[9]=='M'?8:name[9]=='W'?16:name[9]=='D'?4:name[10]=='W'?2:1);
}
uint32_t GetLastError(void){return 183;}
uint32_t WaitForSingleObject(CE_HANDLE h,uint32_t timeout){
#ifdef OASIS_ROUTE96_VIEW
    if(race>=5){
        if(race==5 && (U)h==32)return UINT32_MAX;
        U before=events;
        if(race==6 && (U)h==16)events=(events&31)|64;
        return before&(U)h?0:258;
    }
#endif
    if(race==4){
        U before=events;
        if((U)h==16 && ++reads80==2)events=0;
        return before&(U)h ? 0 : 258;
    }
    if(race==2 && (U)h==16)return UINT32_MAX;
    if(race==3 && (U)h==16){
        U previous=events;
        events^=16;
        return previous&16?0:258;
    }
    if(race && (U)h==16)events=0;
    return events&(U)h?0:258;
}
int CloseHandle(CE_HANDLE h){closes++;return 1;}
#endif
#ifdef OASIS_STATUS92
static U available=53U<<20,queries;
void GlobalMemoryStatus(Memory *m){
    if(m->length!=sizeof(*m))return;
    queries++;
    m->ram=256U<<20;
    m->free=available;
}
#endif
#define HIT(x,y) hit55(((y)<<16)|(x))
int exercise(void){
    W buf[6];
    if(digits63(0,buf)!=1 || buf[0]!='1' || buf[1]!='2' || buf[2]!=':' || buf[5])return 20;
    if(digits63(719,buf)!=1 || buf[1]!='1' || buf[3]!='5' || buf[4]!='9')return 21;
    if(digits63(720,buf)!=2 || buf[1]!='2' || buf[3]!='0' || buf[4]!='0')return 22;
    if(digits63(781,buf)!=2 || buf[0]!='1' || buf[1]!=':' || buf[3]!='1' || buf[4])return 23;
    if(digits63(1440,buf) || buf[0])return 24;
    if(convenience63.units!=5 || convenience63.text[5] || open63.units!=2 || open63.text[2])return 15;
    if(sizeof(Caption63)!=0x804 || ((uintptr_t)&convenience63&3) || ((uintptr_t)&open63&3))return 16;
    if(enabled(STARTUP_ACTION-1) || hit_shortcut(400,29) || hit_shortcut(532,29))return 1;
    if(hit_shortcut(650,30)!=AA_ACTION || hit_shortcut(164,31))return 2;
    settings55.shortcut=2;
    if(hit_shortcut(165,30))return 3;
    home_state.settings_open=5;
    if(hit_shortcut(165,30) || hit_shortcut(567,177) || hit_shortcut(550,112))return 4;
    home_state.settings_open=START63;
    for(int i=0;i<4;i++){
        int left=24+i*190, top=148+i*64;
        if(HIT(left,78)!=FIRST_TAB63+i || HIT(left+181,135)!=FIRST_TAB63+i ||
           HIT(left+182,109) || HIT(left,136))return 5;
        if(HIT(24,top)!=i+1 || HIT(775,top+59)!=i+1 || HIT(776,top) || HIT(24,top+60))return 6;
    }
    if(HIT(550,440)!=5 || HIT(600,39) || HIT(720,34)!=6)return 7;
    home_state.settings_open=LINK63;
    if(HIT(100,166) || HIT(600,373)!=4 || HIT(700,442)!=5)return 25;
    if(HIT(580,240)!=2)return 33;
    home_state.settings_open=MEDIA63;
#ifdef OASIS_MEDIA77
    if(HIT(520,180) || HIT(700,433)!=5 || HIT(705,36)!=6)return 34;
    if(HIT(23,433)||HIT(24,404)!=5||HIT(775,463)!=5||HIT(776,433)||HIT(500,464))return 41;
    if(snapshot77(0)[0]!='A' || snapshot77(1)[0]!=L'미')return 42;
    events=1|8|4;
#ifdef OASIS_ROUTE78
    if(snapshot77(3)[3]!=L'미')return 46;
    events|=16;
    if(snapshot77(3)[6]!=L'중'||snapshot77(2)[0]!=L'미')return 47;
#ifdef OASIS_SNAPSHOT80
    race=4;
    if(snapshot77(3)[0]!=L'미'||opens!=closes)return 49;
    events=1|4|8|16;
    if(snapshot77(0)[0]!=L'미')return 50;
#ifdef OASIS_REFRESH80
    race=0;
    U saved=opens;
    if(refresh80(999)||opens!=saved||!refresh80(1000)||
       settings55.status61!=3||settings55.lease77[6]!=L'중')return 51;
    if(refresh80(2000)||opens!=closes)return 52;
    events=1|4|8;
    saved=opens;
    home_state.clock_pressed=5;
    if(refresh80(3000)||opens!=saved)return 53;
    home_state.clock_pressed=0;
    settings55.thread=(H)1;
    if(refresh80(3000)||opens!=saved)return 54;
    settings55.thread=0;
    if(!refresh80(3000)||settings55.lease77[3]!=L'미')return 55;
    home_state.settings_open=INFO63;
    events=0;
    settings55.update61=0xffffff00u;
    if(refresh80(743)||!refresh80(744)||settings55.status61||
       settings55.lease77[3]!=L'미'||opens!=closes)return 56;
    home_state.settings_open=START63;
    saved=opens;
    if(refresh80(2000)||opens!=saved)return 57;
    home_state.settings_open=MEDIA63;
    if(!refresh80(2000)||settings55.lease77[0]!='A'||opens!=closes)return 58;
#ifdef OASIS_STATUS92
    if(queries)return 59;
    home_state.settings_open=INFO63;
    if(HIT(23,433)||HIT(24,404)!=5||HIT(775,463)!=5||HIT(776,433)||HIT(500,464))return 60;
    if(HIT(664,240)!=2)return 61;
    home_state.settings_open=STATUS92;
    for(int y=148;y<480;y++)if(HIT(642,y))return 62;
    if(HIT(704,32)!=6||HIT(92,91)!=FIRST_TAB63)return 63;
    events=1|2|8;
    if(!refresh80(3000)||settings55.status61!=2||settings55.lease77[3]!=L'미'||
       settings55.free92!=53||queries!=1)return 64;
    available+=1024U;
    if(refresh80(3999)||refresh80(4000)||queries!=2)return 65;
    available-=2048U;
    if(!refresh80(5000)||settings55.free92!=52||queries!=3)return 66;
    events=1|4|8|16;
    if(!refresh80(6000)||settings55.status61!=3||settings55.lease77[6]!=L'중')return 67;
    events|=2;
    available=300U<<20;
    if(!refresh80(7000)||settings55.status61!=4||settings55.lease77[0]!=L'미'||
       settings55.free92!=UINT16_MAX||opens!=closes)return 68;
    events=0;
    if(!refresh80(8000)||settings55.status61!=0||settings55.lease77[0]!='A')return 69;
    W text[9];
    if(amount92(text,UINT16_MAX)[0]!=L'미'||amount92(text,0)!=text||text[0]!='0'||
       text[1]!=' '||text[4]!='B'||text[5])return 70;
    if(amount92(text,4095)!=text||text[0]!='4'||text[1]!='0'||text[2]!='9'||text[3]!='5'||
       text[4]!=' '||text[7]!='B'||text[8])return 71;
    if(amount92(text,52)!=text||text[0]!='5'||text[1]!='2'||text[6])return 72;
#ifdef OASIS_ROUTE96_VIEW
    home_state.settings_open=MEDIA63;
    events=1|2|8|32;
    if(!refresh80(9000)||settings55.path96!=ROUTE96_STOCK||refresh80(10000))return 73;
    events=1|2|8|64;
    if(!refresh80(11000)||settings55.path96!=ROUTE96_CABLE)return 74;
    events=1|2|8|128;
    if(!refresh80(12000)||settings55.path96!=ROUTE96_SPLIT)return 75;
    events|=32;
    if(!refresh80(13000)||settings55.path96)return 76;
    events=1|2|8|128;
    race=5;
    if(snapshot77(2)[3]!=L'미'||settings55.path96)return 77;
    race=6;
    if(snapshot77(2)[0]!=L'미'||settings55.path96)return 78;
    race=0;
    if(snapshot77(2)[3]!=L'미'||settings55.path96!=ROUTE96_CABLE)return 79;
    events=0;
    if(!refresh80(14000)||settings55.path96||opens!=closes)return 80;
#endif
#endif
    events=1|4|8|16;
#endif
#endif
    for(race=2;race<=3;race++)
        if(snapshot77(3)[0]!=L'미'||opens!=closes)return 48;
#else
    if(snapshot77(3)[3]!=L'안')return 43;
    events|=16;
    if(snapshot77(3)[3]!=L'중'||snapshot77(2)[0]!=L'미')return 44;
#endif
    race=1;
    if(snapshot77(3)[0]!=L'미'||opens!=closes)return 45;
#else
    if(HIT(520,180) || HIT(700,433) || HIT(705,36)!=6)return 34;
#endif
    U flags=HOME_AV_USB|HOME_AV_CAN_OPEN|HOME_AV_PAUSED;
    if(media_snapshot63(0,flags|HOME_AV_PRESET_MASK)!=(SEEN63|flags))return 35;
    if(media_snapshot63(1U<<16,flags)!=(SEEN63|RADIO63|(flags&~HOME_AV_SOURCE_MASK)))return 36;
    if(media_snapshot63(0,HOME_AV_SOURCE_MASK|HOME_AV_CAN_OPEN)!=SEEN63)return 37;
    home_state.settings_open=INFO63;
    if(HIT(704,40)!=6 || HIT(555,370))return 26;
    home_state.settings_open=HOME63;
    settings55.shortcut=-1;
    if(HIT(480,240) || stock_shortcut_point()!=QUICK_POINT)return 27;
    settings55.shortcut=1;
    if(HIT(480,240)!=2 || stock_shortcut_point()!=((438U<<16)|238U))return 28;
    home_state.settings_open=RESET63;
    if(HIT(480,308)!=3 || HIT(480,362))return 29;
    home_state.settings_open=13;
    if(HIT(480,308)!=3 || HIT(480,362)!=4)return 30;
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
    uint8_t backup[PREF54_BYTES];
    Preferences54 decoded;
    if(HIT(600,434) || !export54(&settings55.data,backup,sizeof backup) || backup[9]!=1 ||
       !preview54(backup,sizeof backup,&decoded) || decoded.footer)return 38;
    settings55.data.footer=2;
    if(HIT(600,434)!=5 || !export54(&settings55.data,backup,sizeof backup) || backup[9]!=2 ||
       !preview54(backup,sizeof backup,&decoded) || decoded.footer!=2)return 39;
    backup[18]=1;
    if(preview54(backup,sizeof backup,&decoded) || decoded.footer!=2)return 40;
    settings55.thread=(H)1;
    if(HIT(400,365) || HIT(700,41)!=6)return 14;
    return 0;
}
