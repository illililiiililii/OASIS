/* Isolated Home layout and snapshot transitions. No sound driver calls. */
#define OASIS_MEDIA77
#define OASIS_SNAPSHOT80
#define OASIS_REFRESH80
typedef void *H;
typedef unsigned U;
typedef unsigned short W;
typedef struct {int left,top,right,bottom;} CeRect;
typedef struct {U status61;const W *lease77;} Settings55;
static Settings55 settings55;
static struct {int settings_open,options[3];U radio,radio_controls;H heading,body;} home_state;
enum {I30_UI_TEXT,I30_UI_MUTED,I30_UI_RULE,HOME_AV_SOURCE_MASK=0xff00};
static const W *lease,*shown[5];
static int lines,fail,reads;
static const W *snapshot77(int state){++reads;return lease;}
static void i30_ui_text(H dc,H font,const W *text,CeRect r,U color,U align){
    if(lines>=5 || r.left<424 || r.right>776 || r.top<96 || r.bottom>348 ||
       (r.left>610 && align!=2) || (r.left<610 && align))fail=1;
    else shown[lines++]=text;
}
static void i30_ui_fill(H dc,CeRect r,U color){
    if(r.top!=282 || r.bottom!=283 || color!=I30_UI_RULE)fail=1;
}
#include "../src/ce/experiments/soundcard89.h"

int exercise(void){
    if(refresh_sound89(0) || reads || paint_sound89(0) || lines)return 1;
    settings55.status61=2;
    lease=L"AA 점유 중";
    if(!refresh_sound89(2) || reads!=1 || refresh_sound89(2))return 2;
    for(int i=-1;i<3;i++){
        lines=0;
        home_state.options[2]=i;
        if(!paint_sound89(0) || fail || lines!=5 || shown[4]!=lease)return 3;
        if(shown[2][0]!=(i==0?'B':i==1?'U':L'확'))return 4;
    }
    home_state.settings_open=1;
    lease=L"AA 미점유";
    if(refresh_sound89(2) || settings55.lease77==lease)return 5;
    home_state.settings_open=0;
    home_state.radio=1<<16;
    if(refresh_sound89(2) || settings55.lease77!=lease)return 6;
    home_state.radio=0;
    home_state.radio_controls=0x500;
    lease=0;
    if(refresh_sound89(2) || settings55.lease77)return 7;
    home_state.radio_controls=0;
    settings55.status61=4;
    settings55.lease77=L"AA 점유 중";
    lines=0;
    if(!paint_sound89(0) || fail || shown[4][0]!=L'미')return 8;
    if(!refresh_sound89(0) || settings55.lease77)return 9;
    return 0;
}
