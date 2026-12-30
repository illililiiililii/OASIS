/* Independent Home route display. No wave, transport, focus or registry API. */
#define OASIS_MEDIA77
#define OASIS_SNAPSHOT80
#define OASIS_REFRESH80
#define OASIS_CARD96
#define OASIS_ROUTE96_VIEW
typedef void *H;
typedef unsigned U;
typedef unsigned short W;
typedef struct {int left,top,right,bottom;} CeRect;
typedef struct {U status61;const W *lease77;unsigned char path96;} Settings55;
static Settings55 settings55;
static struct {int settings_open,options[3];U radio,radio_controls;H heading,body;} home_state;
enum {I30_UI_TEXT,I30_UI_MUTED,I30_UI_RULE,HOME_AV_SOURCE_MASK=0xff00};
static U paths,reads,lines,failed;
static const W *shown[6];
static int event61(const W *name){
    ++reads;
    return !!(paths & (name[14]=='U'?2:name[16]?4:1));
}
#include "../src/ce/ce_aa_route96.h"
static const W *snapshot77(int state){
    settings55.path96=state==4 ? 0 : read_path96();
    return state==4 ? L"미확인" : L"AA 미점유";
}
static void i30_ui_text(H dc,H font,const W *text,CeRect r,U color,U align){
    if(lines>=6 || r.left<424 || r.right>776 || r.top<96 || r.bottom>348 ||
       (lines==1 && (r.left!=440 || r.right!=760 || r.top!=165 || r.bottom!=224 ||
                     align || color!=I30_UI_TEXT || font!=home_state.body)))failed=1;
    else shown[lines++]=text;
}
static void i30_ui_fill(H dc,CeRect r,U color){
    if(r.top!=282 || r.bottom!=283 || color!=I30_UI_RULE)failed=1;
}
#include "../src/ce/experiments/soundcard89.h"
static int same(const W *a,const W *b){
    while(*a && *a==*b){a++;b++;}
    return *a==*b;
}
int exercise(void){
    const U masks[]={1,2,4,3,4};
    const W *names[]={L"이번 연결   순정 Bluetooth",L"이번 연결   USB 음악",
        L"이번 연결   BT 음악 / USB 안내",L"이번 연결   경로 미확인",L"이번 연결   BT 음악 / USB 안내"};
    settings55.status61=2;
    for(unsigned i=0;i<5;++i){
        paths=masks[i];
        lines=0;
        if(!refresh_sound89(2) || refresh_sound89(2))return 1;
        U before=reads;
        if(!paint_sound89(0) || failed || lines!=6 || !same(shown[1],names[i]) ||
           !same(shown[3],L"Bluetooth") || !same(shown[5],L"AA 미점유") || before!=reads)return 2;
    }
#ifdef OASIS_NEXT99
    for(unsigned mask=0;mask<8;++mask){
        for(int opt=-1;opt<=2;++opt){
            paths=mask;
            home_state.options[2]=opt;
            refresh_sound89(2);
            unsigned path=settings55.path96;
            int later=(opt==0 && mask==2) || (opt==1 && (mask==1 || mask==4));
            lines=0;
            U before=reads;
            if(!paint_sound89(0) || failed || lines!=6 || reads!=before)return 8;
            if(!same(shown[2],later ? L"다음 연결 설정" : L"음악 출력 설정"))return 9;
            const W *plain=opt==0 ? L"Bluetooth" : opt==1 ? L"USB" : L"확인 필요";
            if(!same(shown[3],plain))return 10;
            const W *next=opt ? L"다음 연결  USB" : L"다음 연결  Bluetooth";
            if(!same(preference99(path,opt),later ? next : plain))return 11;
        }
    }
    paths=4;
    home_state.options[2]=1;
    refresh_sound89(2);
    settings55.status61=4;
    lines=0;
    if(!paint_sound89(0) || !same(shown[2],L"음악 출력 설정"))return 12;
    settings55.status61=2;
    home_state.options[2]=0;
#endif
    home_state.settings_open=1;
    paths=1;
    if(refresh_sound89(2) || settings55.path96!=ROUTE96_SPLIT)return 3;
    home_state.settings_open=0;
    home_state.radio=1<<16;
    if(refresh_sound89(2) || settings55.path96!=ROUTE96_STOCK)return 4;
    home_state.radio=0;
    home_state.radio_controls=0x500;
    paths=2;
    if(refresh_sound89(2) || settings55.path96!=ROUTE96_CABLE)return 5;
    home_state.radio_controls=0;
    settings55.status61=4;
    lines=0;
    if(!paint_sound89(0) || failed || !same(shown[1],names[3]) || !same(shown[5],L"미확인"))return 6;
    if(!refresh_sound89(0) || settings55.path96 || settings55.lease77)return 7;
    settings55.status61=0;
    return paint_sound89(0) || refresh_sound89(0);
}
