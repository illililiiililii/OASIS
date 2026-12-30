/* ARM GDI contract test. All operations are local stubs. */
#include <stdint.h>
#define OASIS_SETTINGS63
typedef void *CE_HANDLE;
typedef struct { int left,top,right,bottom; } CeRect;
typedef struct { CeRect dirty; } HomePaint;
enum { SCREEN_WIDTH=800,HOME_HEIGHT=480,MAP_WIDTH=400,PREVIEW_TOP=60,PREVIEW_BOTTOM=394 };
static struct { CE_HANDLE map,panel; int active,settings_open; } home_state;
#define H(n) ((CE_HANDLE)(n))
static unsigned fault,fail,ends,draws,copies,direct,mem,bmp,selected,revoked;
static int encloses(CeRect a,CeRect b)
{
    return b.left>=a.left && b.right<=a.right && b.top>=a.top && b.bottom<=a.bottom;
}
static int stock_camera_active(void) { return fault==6 || (fault==7 && draws); }
static int display_allowed(CE_HANDLE m) { return m==H(1) && !revoked; }
static CE_HANDLE BeginPaint(CE_HANDLE w,HomePaint *ps)
{
    if (w!=H(2)) fail=1;
    ps->dirty=(CeRect){0,0,fault==10 ? 400:800,480};
    return fault==1 ? 0:H(3);
}
static int EndPaint(CE_HANDLE w,HomePaint *ps)
{
    if (w!=H(2) || mem || bmp || selected || !ps) fail=2;
    ++ends;
    return 1;
}
static void paint_contents103(CE_HANDLE d,CeRect dirty)
{
    if (dirty.right!=(fault==10 ? 400:800)) fail=3;
    if (d==H(3)) ++direct;
    else if (d!=H(4) || !mem || !bmp || !selected) fail=4;
    ++draws;
    if (fault==8) home_state.panel=H(10);
    if (fault==9) home_state.map=H(10);
    if (fault==12) home_state.active=0;
    if (fault==13) revoked=1;
}
CE_HANDLE CreateCompatibleDC(CE_HANDLE d)
{
    if (d!=H(3) || mem || fault==10 || fault==11) fail=5;
    if (fault==2) return 0;
    mem=1;
    return H(4);
}
CE_HANDLE CreateCompatibleBitmap(CE_HANDLE d,int x,int y)
{
    if (d!=H(3) || !mem || bmp || x!=800 || y!=480) fail=6;
    if (fault==3) return 0;
    bmp=1;
    return H(5);
}
CE_HANDLE SelectObject(CE_HANDLE dc,CE_HANDLE image)
{
    if (dc!=H(4) || !mem || !bmp || image!=(selected?H(6):H(5))) fail=7;
    if (fault==4) return 0;
    selected=!selected;
    return selected ? H(6):H(5);
}
int DeleteObject(CE_HANDLE obj)
{
    if (obj!=H(5) || selected || !bmp) fail=8;
    bmp=0;
    return 1;
}
int DeleteDC(CE_HANDLE dc)
{
    if (dc!=H(4) || selected || !mem) fail=9;
    mem=0;
    return 1;
}
int BitBlt(CE_HANDLE d,int x,int y,int w,int h,CE_HANDLE s,int sx,int sy,uint32_t op)
{
#ifdef OASIS_FOOTER174
    static const int regions[][4]={{0,394,400,86},{400,60,400,420},{0,0,800,60}};
    if (d!=H(3) || s!=H(4) || x!=sx || y!=sy || op!=0xcc0020 || !selected ||
        draws!=1 || copies>=3 || x!=regions[copies][0] || y!=regions[copies][1] ||
        w!=regions[copies][2] || h!=regions[copies][3] || revoked) fail=10;
    ++copies;
    if (fault==14 || (fault==15 && copies==1) || (fault==16 && copies==2)) revoked=1;
    return fault!=5 && fault!=14 && !(fault==17 && copies==2) && !(fault==18 && copies==3);
#else
    if (d!=H(3) || x || y || w!=800 || h!=480 || s!=H(4) || sx || sy ||
        op!=0xcc0020 || !selected || draws!=1) fail=10;
    ++copies;
    if (fault==14) revoked=1;
    return fault!=5 && fault!=14;
#endif
}
#include "../src/ce/experiments/panel103.h"

int exercise(void)
{
    unsigned scenarios=15;
#ifdef OASIS_FOOTER174
    scenarios=19;
#endif
    for (unsigned i=0;i<3*scenarios;i++) {
        fault=i%scenarios;
        home_state.map=H(1);
        home_state.panel=H(2);
        home_state.settings_open=fault==11;
        home_state.active=1;
        ends=draws=copies=direct=revoked=0;
        paint(H(2));
        if (fail) return 100+fail;
        if (ends!=(fault!=1) || mem || bmp || selected) return 200+fault;
#ifdef OASIS_FOOTER174
        if (copies!=(fault==0 || fault==18 ? 3 : fault==16 || fault==17 ? 2 :
                     fault==5 || fault==14 || fault==15 ? 1 : 0)) return 300+fault;
        if (fault>=15) {
            if (direct!=(fault>=17) || draws!=1+(fault>=17)) return 600+fault;
            continue;
        }
#else
        if (copies!=(fault==0 || fault==5 || fault==14)) return 300+fault;
#endif
        if (direct!=((fault>=2 && fault<=5) || fault==10 || fault==11)) return 400+fault;
        if (draws!=((fault!=1 && fault!=6)+(fault==5))) return 500+fault;
    }
    return 0;
}
