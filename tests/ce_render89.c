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
#define OASIS_MEDIA77
#define OASIS_ROUTE78
#define OASIS_TOUCH78
#define OASIS_BOUND79
#define I30_NATIVE_CLOCK
#define OASIS_SNAPSHOT80
#define OASIS_LAUNCH81
#define OASIS_LAST85
#define OASIS_POST86
#define OASIS_RENDER89
#include "../src/ce/gd13my_home.c"

HomeTarget78 touch78;
HomeState home_state;
#ifdef OASIS_SESSION89
Session89 session89;
#endif
static unsigned third;
#define DISPLAY ((H)8)
static unsigned fault, calls, owner_reads, lookup, stale;
#define MAP ((H)5)
#define RENDER ((H)6)
#define WINDOW ((H)3)
#define OTHER ((H)4)
#define PANEL ((H)7)

#ifdef OASIS_REENTRY110
#define OLD110 ((H)19)
static unsigned other,old_live,stale_clock,now110,held110,interrupted;
static unsigned map_app110(H map){return stale_clock ? 0 : 12;}
H GetCapture(void){return held110==1?OTHER:0;}
int16_t GetKeyState(int k){return held110==2?-32768:0;}
int IsWindow(H w){return w==OLD110?old_live:w==MAP;}
uint32_t GetTickCount(void){return now110;}
#endif
H GetForegroundWindow(void){return fault==1?OTHER:home_state.active?PANEL:MAP;}
H stock_home_current_window(void){return fault==2?OTHER:MAP;}
H stock_home_map_window(void){return fault==3?OTHER:third?DISPLAY:RENDER;}
unsigned stock_home_active_shot(void){
#ifdef OASIS_REENTRY110
    if(other)return CLOCK_SETTINGS_SHOT;
#endif
    return fault==4?24:12;
}
int stock_home_tpeg_visible(void){return fault==5;}
uint32_t GetWindowThreadProcessId(H h,uint32_t *id){
#ifdef OASIS_REENTRY110
    if(h==OLD110 && !old_live)return 0;
#endif
    *id=h==RENDER && fault==6?2:1;
    return h==RENDER && fault==7?3:1;
}
H FindWindowW(const W *cls,const W *title){
    return fault==8 && ++lookup>1?OTHER:WINDOW;
}
H GetWindow(H h,unsigned op){
    if(h!=WINDOW || op!=4)return 0;
    if(fault==9 && ++owner_reads>1)return OTHER;
    return fault==10?0:RENDER;
}
int IsWindowVisible(H h){return h==RENDER?fault!=11:h==DISPLAY?fault!=26:h==WINDOW && fault==12;}
int GetClientRect(H h,CeRect *r){
    if(fault==13)return 0;
    *r=h==MAP?(CeRect){0,0,fault==14,0}:(CeRect){0,0,800,480-(fault==15)};
    return h==MAP || h==RENDER || h==DISPLAY;
}
int ClientToScreen(H h,CePoint *p){
    if(fault==16)return 0;
    p->x=fault==17 && h==RENDER;
    p->y=fault==18 && h==MAP;
    if(h==RENDER){
        if(fault==21)p->x=799;
        if(fault==22)p->x=801;
        if(fault==23)p->x=-800;
        if(fault==24){p->x=800;p->y=1;}
        if(fault==25)p->x=800;
    }
    if(h==DISPLAY)p->x=fault==27?799:800;
    if(fault==19 && h==RENDER)stale=1; /* Camera during final geometry read */
    return 1;
}
H CreateEventW(void *a,int b,int c,const W *name){
    return (H)(name[0]=='O'?1:name[20]=='C'?2:3);
}
uint32_t GetLastError(void){return 183;}
uint32_t WaitForSingleObject(H h,uint32_t ms){
    if(h==(H)1)return fault==20?258:0;
    if(h==(H)2)return stale?0:258;
    return 0;
}
int CloseHandle(H h){return 1;}
H WindowFromPoint(CePoint p){return 0;}
void stock_home_navigation(unsigned op){calls+=100;}
#ifdef OASIS_TRACE100
static unsigned identity_events;
void OutputDebugStringW(const W *msg){
    const W *expected=L"O89 identity\r\n";
    while(*msg && *msg==*expected){msg++;expected++;}
    if(!*msg && !*expected)identity_events++;
}
#else
void OutputDebugStringW(const W *msg){}
#endif
int32_t SendMessageW(H w,unsigned msg,unsigned op,int32_t owner){
    ++calls;
#ifdef OASIS_REENTRY110
    if(interrupted==1)stale=1;
    if(interrupted==2)held110=1;
    if(interrupted==3)return 0;
    if(interrupted==4)session89.projection=OTHER;
    if(interrupted==5)stale_clock=1;
#endif
    if(w!=WINDOW || msg!=O62_MESSAGE || owner!=(int32_t)RENDER)return 0;
    return op==O62_QUERY?O62_PARKED:op==O62_RESUME?O62_HANDLED:0;
}

int exercise(void){
#ifdef OASIS_SESSION89
    third=1;
    if(link62(MAP,O62_QUERY) || calls)return 91;
    remember89(MAP);
    if(session89.projection!=WINDOW || session89.render!=DISPLAY || session89.owner!=RENDER)return 92;
#ifdef OASIS_REENTRY110
#ifdef OASIS_RETIRE112
    for(unsigned i=0;i<6;++i){
        session89.shot=OLD110;
        home_state.restore_input=OTHER;
        home_state.restore_map=i==1?OTHER:OLD110;
        home_state.reopen_home=i==2?1:i==3?2:i==4?3:-1;
        old_live=i==5;
        retire112(&session89);
        if(!i && (home_state.restore_map || home_state.restore_input || home_state.reopen_home))return 305;
        if(i && (!home_state.restore_map || !home_state.restore_input || !home_state.reopen_home))return 306+i;
    }
    home_state.restore_map=home_state.restore_input=0;
    home_state.reopen_home=old_live=0;
#endif
    for(unsigned n=0;n<=42;n++){
        calls=owner_reads=lookup=0;
        session89.shot=OLD110;
        touch78.window=WINDOW;
        touch78.service=1;
        other=1;
        if(n!=1)other110();
        other=0;
        if(n!=2)learned110(MAP);
        if(n==3)old_live=1;
        if(n==4)stale_clock=1;
        if(n==5)now110+=5001;
        if(n==6)held110=1;
        if(n==7)held110=2;
        if(n==8)home_state.entry_pressed=1;
        if(n==9)home_state.quick_input=OTHER;
        if(n==10)home_state.active=1;
        if(n>=11 && n<=15)interrupted=n-10;
        if(n>=16)fault=n-15;
        idle_map110();
        if(n==0){
            if(session89.shot!=MAP || calls!=1 || touch78.service!=-1 || touch78.window)return 250;
            idle_map110();
            if(calls!=1 || link62(MAP,O62_QUERY)!=O62_PARKED)return 251;
        }else if(session89.shot!=OLD110 || calls>1)return 252+n;
        other=old_live=held110=stale_clock=interrupted=stale=fault=calls=0;
        home_state.active=home_state.entry_pressed=0;
        home_state.quick_input=0;
        remember89(MAP);
    }
#endif
#endif
#ifdef OASIS_TRACE100
    /* Each different field must still block both query and resume. */
    for(unsigned n=0;n<6;n++){
        Session89 launch=session89;
        unsigned prior=identity_events;
        if(n==0)session89.projection=OTHER;
        if(n==1)session89.shot=OTHER;
        if(n==2)session89.owner=OTHER;
        if(n==3)session89.gui++;
        if(n==4)session89.pid++;
        if(n==5)session89.render=0;
        if(link62(MAP,O62_QUERY) || for_target79(MAP,O62_RESUME,WINDOW) || calls)
            return 220+n;
        const W *const messages[]={L"O100 projection\r\n",L"O100 shot\r\n",
            L"O100 owner\r\n",L"O100 thread\r\n",L"O100 process\r\n",L"O100 missing\r\n"};
        if(!session89.reason || identity_events!=prior+1)return 230+n;
        for(unsigned j=0;;j++){
            if(session89.reason[j]!=messages[n][j])return 240+n;
            if(!messages[n][j])break;
        }
        session89=launch;
    }
#endif
    for(fault=1;fault<=24;fault++){
        lookup=owner_reads=stale=calls=0;
        if(for_target79(MAP,O62_RESUME,WINDOW) || calls)return 100+fault;
    }
    fault=stale=0;
    if(link62(MAP,O62_RESUME) || for_target79(MAP,O62_RESUME,OTHER) || calls)return 201;
    if(link62(MAP,O62_QUERY)!=O62_PARKED || calls!=1)return 202;
    home_state.map=MAP;
    home_state.panel=PANEL;
    home_state.active=1;
    if(for_target79(MAP,O62_QUERY,WINDOW)!=O62_PARKED || calls!=2)return 203;
    home_state.map=OTHER;
    if(for_target79(MAP,O62_QUERY,WINDOW) || calls!=2)return 204;
    home_state.active=0;
    if(for_target79(MAP,O62_RESUME,WINDOW)!=O62_HANDLED || calls!=3)return 205;
    fault=25;
#ifdef OASIS_SESSION89
    for(;fault<=27;fault++){
        if(for_target79(MAP,O62_RESUME,WINDOW) || calls!=3)return 209;
    }
    fault=0;
    third=0;
    if(for_target79(MAP,O62_RESUME,WINDOW) || calls!=3)return 210;
    remember89(MAP);
    if(link62(MAP,O62_QUERY)!=O62_PARKED || calls!=4)return 211;
    session89.owner=OTHER;
    if(link62(MAP,O62_QUERY) || calls!=4)return 212;
    session89.owner=RENDER;
    session89.projection=OTHER;
    if(for_target79(MAP,O62_RESUME,WINDOW) || calls!=4)return 213;
    fault=2;
    remember89(MAP);
    fault=0;
    if(session89.projection || link62(MAP,O62_QUERY) || calls!=4)return 214;
#elif defined(OASIS_SIBLING89)
    if(link62(MAP,O62_QUERY)!=O62_PARKED || calls!=4)return 206;
    if(for_target79(MAP,O62_RESUME,WINDOW)!=O62_HANDLED || calls!=5)return 207;
#else
    if(link62(MAP,O62_QUERY) || calls!=3)return 208;
#endif
    return 0;
}
