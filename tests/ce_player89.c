/* Check exactly what the CE painter hands to DrawText, including stale states. */
#include "../src/ce/gd13my_home_radio.h"
#define OASIS_FOLDER88
#include "../src/ce/experiments/folder88.h"
typedef struct {int left,top,right,bottom;} CeRect;
static struct {CE_HANDLE body,heading;} home_state;
enum {I30_UI_TEXT=1,I30_UI_MUTED,I30_UI_WARNING,TEXT_END_ELLIPSIS=0x8000};
static const CE_WCHAR *labels[4];
static unsigned colors[4],fail;
static void i30_ui_text(CE_HANDLE dc,CE_HANDLE font,const CE_WCHAR *text,
                        CeRect box,unsigned color,unsigned flags)
{
    unsigned index=box.top==102 ? (box.left==436 ? 0:1) : box.top==147 ? 2:3;
    if(labels[index] || box.top<98 || box.left<428 || box.right>778 || box.bottom>269 ||
       box.left>=box.right || box.top>=box.bottom || (index<2 && box.right>727) ||
       (index==0 && box.right>=595) || (index==1 && box.left<595) ||
       flags!=(index>=2 ? 0x8800U:index==1 ? 2U:0U))fail=1;
    colors[index]=color;
    labels[index]=text;
}
#include "../src/ce/experiments/player89.h"

static int equal(const CE_WCHAR *a,const CE_WCHAR *b)
{
    if(!a || !b)return a==b;
    while(*a && *a==*b){++a;++b;}
    return *a==*b;
}
static int verify(unsigned flags, const CE_WCHAR *input,const CE_WCHAR *status,
                  const CE_WCHAR *title,const CE_WCHAR *detail,int suppress)
{
    struct {CE_WCHAR before,data[HOME_AV_TITLE_CAPACITY],after;} test;
    test.before=1234;test.after=5678;
    for(unsigned i=0;i<4;++i)labels[i]=0;
    for(unsigned i=0;;++i){
        if(i==HOME_AV_TITLE_CAPACITY)return 0;
        if(!(test.data[i]=input[i]))break;
    }
    paint_player89(0,flags,test.data,status);
    return !fail && test.before==1234 && test.after==5678 &&
           equal(labels[0],(flags&HOME_AV_SOURCE_MASK)==HOME_AV_BT ? L"Bluetooth":L"USB") &&
           equal(labels[1],suppress ? 0:status) && equal(labels[2],title) && equal(labels[3],detail) &&
           colors[2]==(flags & HOME_AV_MEDIA_ERROR ? I30_UI_WARNING:I30_UI_TEXT) &&
           (!labels[1] || colors[1]==(flags&HOME_AV_PLAYING ? I30_UI_TEXT:I30_UI_MUTED));
}
int exercise(void)
{
    if(!verify(HOME_AV_BT|HOME_AV_PLAYING,L"바다 & 별\037윤슬",L"재생 중",L"바다 & 별",L"윤슬",0))return 1;
    if(!verify(HOME_AV_BT|HOME_AV_PAUSED,L"\037가수\037협연",L"일시 정지",L"곡 정보 없음",L"가수 협연",0))return 2;
    if(!verify(HOME_AV_USB|HOME_AV_PAUSED,L"\\USB\\음악\\길.MP3",L"일시 정지",L"길.MP3",L"음악",0))return 3;
    if(!verify(HOME_AV_USB,L"\\USB\\곡.wav",0,L"곡.wav",0,0))return 4;
    if(!verify(HOME_AV_USB,L"노래 제목",0,L"노래 제목",0,0))return 5;
    if(!verify(HOME_AV_USB|HOME_AV_MEDIA_ERROR|HOME_AV_PLAYING,L"old",L"재생 중",L"장치를 읽을 수 없음",0,1))return 6;
    if(!verify(HOME_AV_USB|HOME_AV_MEDIA_LOADING,L"old",L"읽는 중",L"읽는 중",0,1))return 7;
    if(!verify(HOME_AV_USB|HOME_AV_MEDIA_EMPTY,L"old",L"파일 없음",L"재생 가능한 파일 없음",0,1))return 8;
    if(!verify(HOME_AV_BT|HOME_AV_MEDIA_WAITING,L"old\037old",0,L"연결 대기",0,1))return 9;
    if(!verify(HOME_AV_BT,L"",0,L"곡 정보 없음",0,0))return 10;
    CE_WCHAR full[64];
    for(unsigned i=0;i<63;++i)full[i]=L'가';
    full[63]=0;
    if(!verify(HOME_AV_BT|HOME_AV_PLAYING,full,L"재생 중",full,0,0))return 11;
    full[62]=31;
    CE_WCHAR copy[63];
    for(unsigned i=0;i<62;++i)copy[i]=full[i];
    copy[62]=0;
    if(!verify(HOME_AV_BT,full,0,copy,0,0))return 12;
    return 0;
}
