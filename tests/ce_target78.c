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
#include "../src/ce/gd13my_home.c"

HomeTarget78 touch78;
static unsigned mask, sent, called, lookups;
static int parked;
#ifdef OASIS_TEST86
static unsigned menu86, hidden86, moves86;
#endif

CE_HANDLE FindWindowW(const W *cls,const W *title){
#ifdef OASIS_TEST86
    if(hidden86 && menu86==2)return (H)4;
    if(hidden86 && menu86==3)return 0;
#endif
#ifdef OASIS_LAUNCH81
    if (mask&8192) return ((mask&16384) && ++lookups>1) ? (H)3 : 0;
#endif
    if ((mask&1024) && ++lookups > 1) return (H)4;
    return mask&1 ? (H)4 : (H)3;
}
CE_HANDLE CreateEventW(void *a,int b,int c,const W *name){
    return (H)(name[0]=='O'?1:name[20]=='C'?2:3);
}
uint32_t GetLastError(void){return 183;}
uint32_t WaitForSingleObject(H h,uint32_t ms){
    if(h==(H)1)return mask&2?258:mask&4?UINT32_MAX:0;
    if(h==(H)2)return mask&8?0:258;
    return mask&16?258:0;
}
int CloseHandle(H h){return 1;}
H stock_home_current_window(void){return (H)5;}
uint32_t GetWindowThreadProcessId(H h,uint32_t *id){
    *id=(mask&32)&&h==(H)3?2:1;
    return (mask&64)&&h==(H)3?2:1;
}
static unsigned owners;
H GetWindow(H h,unsigned op){
#ifdef OASIS_TEST86
    if(hidden86 && menu86==4)return (H)8;
    if(hidden86 && menu86==5)mask|=8;
#endif
    if(mask==32768 && ++owners==2)mask|=8; /* Camera.Active during owner recheck */
    if((mask&2048) && ++owners>1)return (H)8;
    return mask&128?(H)8:(H)5;
}
unsigned stock_home_active_shot(void){return mask&256?24:12;}
int stock_home_tpeg_visible(void){
#ifdef OASIS_TEST86
    if(hidden86 && menu86==6)mask|=8;
#endif
    if(mask==4096) mask |= 2; /* service disappears after the initial query */
    return !!(mask&512);
}
#ifdef OASIS_TEST86
int IsWindowVisible(H h){return menu86 && !hidden86 && h==(H)3;}
H WindowFromPoint(CePoint p){return menu86 ? (H)3 : 0;}
void stock_home_navigation(unsigned op){if(op==4)moves86++;else called++;}
#else
int IsWindowVisible(H h){return 0;}
H WindowFromPoint(CePoint p){return 0;}
void stock_home_navigation(unsigned op){called++;}
#endif
void OutputDebugStringW(const W *msg){}
int32_t SendMessageW(H w,unsigned msg,unsigned op,int32_t owner){
#ifdef OASIS_TEST86
    if(menu86 && w==(H)3 && msg==O62_MESSAGE && op==O62_KEY && owner==5){
        hidden86++;
        if(menu86==7)mask|=512;
        if(menu86==8)mask&=~256;
        if(menu86==9)mask|=8;
        return O62_HANDLED;
    }
#endif
    if(w!=(H)3||msg!=O62_MESSAGE||op!=O62_RESUME||owner!=5){called++;return 0;}
    sent++;
    if(!parked)return 0;
    parked=0;
    return O62_HANDLED;
}

int exercise(void){
    mask=0;
    press78();
#ifdef OASIS_SNAPSHOT80
    const unsigned limit=8192;
#else
    const unsigned limit=2048;
#endif
    for(mask=1;mask<limit;mask<<=1){
        parked=1;
        if(resume78(touch78,(H)5)||!parked||sent||called)return mask;
    }
#ifdef OASIS_LAST85
    mask=32768;owners=0;
    if(resume78(touch78,(H)5)||!(mask&8)||!parked||sent||called)return 1009;
#endif
    mask=0;
    if(!resume78(touch78,(H)5)||parked||sent!=1||called)return 1001;
    if(resume78(touch78,(H)5)||parked||sent!=2||called)return 1002;
    mask=2;
    press78();
    if(!same78(touch78))return 1003;
#ifdef OASIS_LAUNCH81
    if(start81(touch78))return 1005; /* stable stale HWND, no service */
    HomeTarget78 empty={0,0};
    mask=8192|2;
    if(!start81(empty))return 1006;
    mask=8192;
    if(start81(empty))return 1007;
    lookups=0;mask=8192|2|16384;
    if(start81(empty))return 1008;
#endif
    mask=0;
    if(same78(touch78)||resume78(touch78,(H)5)||sent!=2)return 1004;
#ifdef OASIS_TEST86
    /* During hide the owner, projection or camera state may change. The
       original key stays consumed, but no stale navigation is allowed. */
    for(menu86=1;menu86<=9;menu86++){
        mask=256;hidden86=moves86=called=0;
        if(link62(0,O62_KEY)!=O62_HANDLED || hidden86!=1 || called ||
                moves86!=(menu86==1))return 1100+menu86;
    }
#endif
    return 0;
}
