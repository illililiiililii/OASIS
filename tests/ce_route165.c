/* Product SW observation. Real session/lease functions with isolated CE events. */
#define I30_DEVICE_BUILD 1
#define I30_USB_GUIDANCE 1
#define I30_CE_WAVE_NATIVE 1
#define I30_RUNTIME_ACCELERATION 1
#define I30_VIDEO_WORKER 1
#define I30_DEVICE_ROUTE_STATUS 1
#include "../src/ce/ce_aa_projection.c"

enum { LINK=1, MONITOR=2, WAVE=4, USB=8, BT=16, SW=32 };
static unsigned live, held, collision, error, denied, bad, closing, opens, closes, failed;
static I30Playback output;
static CE_HANDLE top;
static unsigned unresolved;
int i30_playback_observation_clear(void) {return !unresolved;}
static unsigned id(const CE_WCHAR *name)
{
    static const CE_WCHAR *names[]={L"OASIS.61.Service", L"OASIS.77.Monitor", L"OASIS.77.Wave",
                                    ROUTE96_USB, ROUTE96_BT, L"OASIS.61.SW"};
    for (unsigned i=0;i<6;i++) {
        const CE_WCHAR *p=names[i], *q=name;
        while (*p && *p==*q) {++p; ++q;}
        if (*p==*q) return 1U<<i;
    }
    ++bad;
    return 0;
}
CE_HANDLE CreateEventW(void *s, int manual, int initial, const CE_WCHAR *name)
{
    unsigned bit=id(name);
    if (!manual || initial || s || (live&bit)) ++bad;
    error=collision==bit ? CE_ERROR_ALREADY_EXISTS : 0;
    live|=bit;
    ++opens;
    return (CE_HANDLE)bit;
}
uint32_t GetLastError(void) {return error;}
int EventModify(CE_HANDLE handle,uint32_t action)
{
    unsigned bit=(unsigned)handle;
    if (!(live&bit) || collision==bit) ++bad;
    if (action==3) {
        if (bit==denied) return 0;
        if (bit==MONITOR && (!(held&LINK) || !(held&(BT|USB)))) ++bad;
        held|=bit;
    } else if (action==2) {
        if (bit==WAVE && (closing || (failed && (held&MONITOR)))) ++bad;
        held&=~bit;
    } else ++bad;
    return 1;
}
int CloseHandle(CE_HANDLE handle)
{
    unsigned bit=(unsigned)handle;
    if (!(live&bit) || (held&bit)) ++bad;
    live&=~bit;
    ++closes;
    return 1;
}
CE_HANDLE FindWindowW(const CE_WCHAR *cls,const CE_WCHAR *title) {return title ? (CE_HANDLE)1 : NULL;}
CE_HANDLE GetForegroundWindow(void) {return top;}
int IsWindowVisible(CE_HANDLE h) {return 0;}
int GetClientRect(CE_HANDLE w,CeRect *r) {return 0;}
CE_HANDLE GetWindow(CE_HANDLE h,unsigned how) {return NULL;}
int32_t GetWindowLongW(CE_HANDLE h,int index) {return 0;}
uint32_t WaitForSingleObject(CE_HANDLE h,uint32_t wait) {++bad; return 258;}
void OutputDebugStringW(const CE_WCHAR *text) {}
void *LocalFree(void *p) {++bad; return p;}
MMRESULT i30_playback_release(I30Playback *player)
{
    if (player!=&output || ((held&MONITOR) && !(held&WAVE))) ++bad;
    closing=0;
    return failed ? WAVERR_STILLPLAYING : MMSYSERR_NOERROR;
}
static int check(unsigned usb, unsigned playback, unsigned conflict, unsigned fail, unsigned refuse)
{
    Projection v={.window=(CE_HANDLE)1,.granted_focus=PROJECTED,.acceleration=I30_ACCEL_SOFTWARE,
                  .usb_audio=usb,.playback=playback};
    unsigned route=usb ? USB : BT;
    failed=refuse;
    collision=conflict;
    denied=fail;
    unsigned blocked=conflict|fail;
    unsigned expected=blocked&LINK ? 0 : LINK;
    if (expected && !(blocked&(MONITOR|route)) && (!usb || playback)) expected|=MONITOR|route;
    begin_route165(&v);
    if (held!=expected || bad || v.audio_focused || v.audio_output) return 1;
    top=0;
    observe_frame165(&v,1,1);
    top=v.window;
    observe_frame165(&v,0,1);
    if (held!=expected) return 2;
    observe_frame165(&v,1,1);
    if (held!=(expected|((expected && !(blocked&SW))?SW:0))) return 3;
    observe_frame165(&v,1,0);
    if (held!=expected) return 4;
    v.audio_output=&output;
    wave_lease77(&v);
    wave_lease77(&v);
    if (blocked&WAVE) expected&=LINK;
    if (held!=(expected|((expected&MONITOR)?WAVE:0))) return 5;
    closing=1;
    if (release_audio_output(&v)==failed || closing || v.audio_output || bad) return 6;
    if (held!=(failed?(expected&LINK):expected)) return 7;
    retire_monitor77(&v);
    clear61(&v.link61);
    if (held || live || opens!=closes || bad) return 8;
    return 0;
}
static int pending_close(unsigned usb)
{
    Projection v={.playback=1,.usb_audio=usb};
    unsigned route=usb ? USB : BT;
    /* The preceding session could not close. A new service must not
     * present an unowned device or take ownership to query its state. */
    unresolved=1;
    begin_route165(&v);
    if (held!=LINK || v.monitor77 || v.route96) return 1;
    clear61(&v.link61);
    unresolved=0;
    begin_route165(&v);
    if (held!=(LINK|MONITOR|route)) return 2;
    wave_lease77(&v);
    if (held!=(LINK|MONITOR|route)) return 3;
    /* Failed acquire with a retained driver or another live owner. */
    unresolved=1;
    wave_lease77(&v);
    if (held!=LINK || v.wave77 || v.monitor77 || v.route96) return 4;
    unresolved=0;
    clear61(&v.link61);
    return bad || held || live || opens!=closes;
}
int exercise(void)
{
    if (pending_close(0) || pending_close(1)) return 9000;
    for (unsigned mask=0;mask<8;++mask)
        for (unsigned b=0;b<7;++b)
            for (unsigned f=0;f<2;++f) {
                unsigned bit=b ? (1U<<(b-1)) : 0;
                int r=check(mask&1,(mask>>1)&1,f?bit:0,f?0:bit,mask>>2);
                if (r) return 1000*mask+100*b+10*f+r;
            }
    return 0;
}
