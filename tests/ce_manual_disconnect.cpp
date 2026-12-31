/* Exercise the production manual-session status callback and map timer on ARM. */
#include "../src/ce/ce_aa_native_display.cpp"
#ifdef CHECK_A011_MISSING_ROUTE
#include "../src/ce/experiments/route62.h"
#endif
#ifdef OASIS_CLAIM56
#include "../src/ce/experiments/return56.h"
#endif

static CE_HANDLE map = (CE_HANDLE)1, popup = (CE_HANDLE)2, worker = (CE_HANDLE)3;
static CE_HANDLE cancel = (CE_HANDLE)4, video = (CE_HANDLE)5, stopped = (CE_HANDLE)6;
static bool visible, cancelled, destroyed, active, camera, exited, video_stop;
static uint32_t tick;
static Projection state;
#ifdef OASIS_RECHECK55
static bool resume_on_event;
#ifdef OASIS_CLAIM56
static CE_HANDLE token=(CE_HANDLE)10;
static bool issued56, accepted56, after_check56, after_claim56;
static void worker56() {
    if (i30_take_stop(token)) {
        accepted56=true;
        video_stop=false;
        active=true;
        state.picture_ready=1;
    }
}
#endif
#endif
static bool cancel_wait_failed, driver_available, thread_starts;
static unsigned project_calls, create_thread_calls;
static Projection *window_state;
static Projection *retire_at_budget_commit;
#ifdef OASIS_GRACE19
static unsigned exits;
#endif

extern "C" {
uint32_t GetTickCount() { return tick; }
int32_t InterlockedExchange(volatile int32_t *p, int32_t v)
{
    int32_t old = *p;
    *p = v;
    return old;
}
int32_t InterlockedCompareExchange(volatile int32_t *p, int32_t v, int32_t expected)
{
    if (retire_at_budget_commit && p == &retire_at_budget_commit->automatic_budget && v != expected) {
        Projection *retiring = retire_at_budget_commit;
        retire_at_budget_commit = nullptr;
        retire_automatic_budget(retiring);
    }
    return *p == expected ? InterlockedExchange(p, v) : *p;
}
int32_t InterlockedIncrement(volatile int32_t *p) { return ++*p; }
int32_t InterlockedDecrement(volatile int32_t *p) { return --*p; }
#ifdef OASIS_EXIT55
static unsigned trace55;
void OutputDebugStringW(const CE_WCHAR *text) {
    const CE_WCHAR *prefix=L"O55 exit ";
    while (*prefix) if (*prefix++!=*text++) return;
    if (text[0]=='s' && text[1]=='t') trace55=trace55*10+1;
    if (text[0]=='s' && text[1]=='i') trace55=trace55*10+2;
}
#else
void OutputDebugStringW(const CE_WCHAR *) {}
#endif
#ifdef OASIS_OWNER54
static bool covered;
CE_HANDLE WindowFromPoint(CePoint) { return covered ? (CE_HANDLE)44 : visible ? popup : map; }
CE_HANDLE GetParent(CE_HANDLE) { return nullptr; }
#endif
int IsWindow(CE_HANDLE w) { return w == map || (w == popup && !destroyed); }
#ifdef OASIS_TRANSITION83
static bool stop_during_visibility;
#endif
int IsWindowVisible(CE_HANDLE w) {
#ifdef OASIS_TRANSITION83
    if(w==popup && stop_during_visibility) cancelled=true;
#endif
    return w == map || (w == popup && visible);
}
CE_HANDLE GetWindow(CE_HANDLE w, unsigned flag)
{
    return w == popup && (flag == CE_GW_OWNER || flag == CE_GW_NEXT) ? map : nullptr;
}
int32_t GetWindowLongW(CE_HANDLE w, int index)
{
    return w == popup && index == CE_GWL_USERDATA ?
           static_cast<int32_t>(reinterpret_cast<uintptr_t>(window_state)) : 0;
}
int32_t SetWindowLongW(CE_HANDLE w, int index, int32_t value)
{
    const int32_t previous = GetWindowLongW(w, index);
    if (w == popup && index == CE_GWL_USERDATA)
        window_state = reinterpret_cast<Projection *>(static_cast<uint32_t>(value));
    return previous;
}
int KillTimer(CE_HANDLE, uintptr_t) { return 1; }
int32_t DefWindowProcW(CE_HANDLE, uint32_t, uint32_t, int32_t) { return 0; }
// Paint is linked through the window procedure but the lifecycle tests must not paint.
CE_HANDLE CreateSolidBrush(uint32_t) { __builtin_trap(); }
CE_HANDLE SelectObject(CE_HANDLE, CE_HANDLE) { __builtin_trap(); }
int FillRect(CE_HANDLE, const CeRect *, CE_HANDLE) { __builtin_trap(); }
int DrawTextW(CE_HANDLE, const CE_WCHAR *, int, CeRect *, uint32_t) { __builtin_trap(); }
int SetBkMode(CE_HANDLE, int) { __builtin_trap(); }
uint32_t SetTextColor(CE_HANDLE, uint32_t) { __builtin_trap(); }
CE_HANDLE GetStockObject(int) { __builtin_trap(); }
int ValidateRect(CE_HANDLE, const CeRect *) { __builtin_trap(); }
#if !defined(I30_DDRAW_RECHECK_TRIAL) && !defined(I30_CE_DDRAW_OUTPUT)
CE_HANDLE GetDCEx(CE_HANDLE, CE_HANDLE, uint32_t) { __builtin_trap(); }
int ReleaseDC(CE_HANDLE, CE_HANDLE) { __builtin_trap(); }
#endif
#ifdef I30_CE_DDRAW_OUTPUT
CE_HANDLE LoadLibraryW(const CE_WCHAR *) { __builtin_trap(); }
void (*GetProcAddressW(CE_HANDLE, const CE_WCHAR *))(void) { __builtin_trap(); }
int FreeLibrary(CE_HANDLE) { __builtin_trap(); }
#endif
int GetClientRect(CE_HANDLE w, CeRect *r) { *r = {0, 0, 800, 480}; return w == map; }
int ClientToScreen(CE_HANDLE, CePoint *) { return 1; }
int SetWindowPos(CE_HANDLE w, CE_HANDLE, int, int, int, int, uint32_t flags)
{
    if (w != popup) return 0;
    if (flags & swp_show) visible = true;
    if (flags & swp_hide) visible = false;
    return 1;
}
int DestroyWindow(CE_HANDLE w) { destroyed = w == popup && !visible && cancelled && exited; return destroyed; }
int InvalidateRect(CE_HANDLE, const CeRect *, int) { return 1; }
int DeleteObject(CE_HANDLE) { return 1; }
int CloseHandle(CE_HANDLE) { return 1; }
CE_HANDLE GetProcessHeap() { return nullptr; }
int HeapFree(CE_HANDLE, uint32_t, void *) { return 1; }
CE_HANDLE CreateThread(void *, uint32_t, CE_THREAD, void *, uint32_t, uint32_t *)
{
    ++create_thread_calls;
    return thread_starts ? worker : nullptr;
}
CE_HANDLE CreateEventW(void *, int manual, int initial, const CE_WCHAR *name)
{
#ifdef OASIS_CLAIM56
    if (!manual && !initial && name) {
        const CE_WCHAR *p=I30_AA_STOP_CLAIM, *q=name;
        while (*p && *p==*q) { ++p; ++q; }
        if (!*p && !*q) {
            if (after_check56) worker56();
            return token;
        }
    }
#else
    (void)manual; (void)initial;
#endif
#ifdef OASIS_GRACE19
    const CE_WCHAR *local = I30_AA_LOCAL_EXIT, *n = name;
    while (*local && *local == *n) { ++local; ++n; }
    if (!*local && !*n) {
#ifdef OASIS_RECHECK55
        if(resume_on_event) {
            video_stop=false; /* projection worker accepted a new picture */
            active=true;
            state.picture_ready=1;
        }
#endif
        return (CE_HANDLE)9;
    }
#endif
    const CE_WCHAR *safe = I30_STOCK_DISPLAY_SAFE;
    while (*safe && *safe == *name) { ++safe; ++name; }
    return !*safe && !*name ? (CE_HANDLE)7 : (CE_HANDLE)8;
}
uint32_t GetLastError() { return CE_ERROR_ALREADY_EXISTS; }
uint32_t WaitForSingleObject(CE_HANDLE event, uint32_t)
{
#ifdef OASIS_CLAIM56
    if (event==token) {
        if (!issued56) return 258;
        issued56=false;
        return 0;
    }
#endif
    if (event == cancel && cancel_wait_failed)
        return UINT32_MAX;
    return ((event == worker && exited) || (event == cancel && cancelled) ||
            (event == video && active) || (event == stopped && video_stop) ||
            event == (CE_HANDLE)7 || (event == (CE_HANDLE)8 && camera)) ? 0 : 258;
}
int EventModify(CE_HANDLE event, uint32_t op)
{
#ifdef OASIS_GRACE19
#ifdef OASIS_CLAIM56
    if (event==(CE_HANDLE)9 && op==3 && after_claim56) worker56();
#endif
    if (event == (CE_HANDLE)9 && op == 3) ++exits;
#endif
    if (event == cancel && op == 3) cancelled = true;
    return 1;
}
int i30_usb_file_exists(const CE_WCHAR *) { return driver_available; }
const CE_WCHAR *i30_usb_project(CE_HANDLE, I30UsbStatus, void *)
{
    ++project_calls;
    return L"listener ended";
}
}

static void start(bool automatic, bool frame)
{
    visible = true;
    tick = 10;
    cancelled = destroyed = camera = exited = video_stop = manual_hold = false;
    state = {};
    state.worker = worker;
    state.map = map;
    state.cancel = cancel;
    state.video = video;
    state.video_stopped = stopped;
    state.automatic = automatic;
    state.automatic_budget = automatic ? automatic_failures : retired_failure_budget;
    active = frame;
    report_status(&state, I30_USB_MEDIA);
    refresh(popup, &state);
}

#if defined(I30_DDRAW_RECHECK_TRIAL) || defined(I30_CE_DDRAW_OUTPUT)
static unsigned releases;
static bool clipped;
static void release(CE_HANDLE w) { releases += w == popup ? 1 : 99; }
extern "C" CE_HANDLE GetDCEx(CE_HANDLE w, CE_HANDLE, uint32_t) { return w; }
extern "C" int GetClipBox(CE_HANDLE, CeRect *box)
{
    *box = {0, 0, 800, clipped ? 479 : 480};
    return 2;
}
extern "C" int ReleaseDC(CE_HANDLE, CE_HANDLE) { return 1; }
#endif

#ifdef CHECK_PRESENT109
static int display109;
static I30UsbProjectionStatus fail109;
static int frame109(CE_HANDLE, const I30VideoGeometry *, const uint8_t *,
                    int (*valid)(void *), void *arg)
{
    if (!valid(arg)) __builtin_trap();
    if (fail109!=I30_USB_MEDIA) report_status(&state,fail109);
    return display109;
}
static int between_refresh109()
{
    I30VideoGeometry g={800,480,0,0,800,480};
    I30DdrawCopy packet={I30_DDRAW_FRAME_TAG,sizeof(g)+576000U,&g};
    const I30UsbProjectionStatus ends[] = {
        I30_USB_VERSION_FAILED,I30_USB_MEDIA_FAILED,I30_USB_RECONNECT,I30_USB_UNAVAILABLE
    };
    for(auto event:ends) for(unsigned mode=0;mode<7;mode++){
        start(mode==2,false);
        state.ddraw_module=popup;
        state.ddraw_present=frame109;
        state.ddraw_yield=release;
        camera=mode==3;
        clipped=mode==4;
        display109=mode==1?I30_DDRAW_REJECTED:I30_DDRAW_PRESENTED;
        fail109=mode==5?event:I30_USB_MEDIA;
        bool shown=ddraw_frame(popup,&state,&packet)==1;
        if(shown!=(mode==0 || mode==5 || mode==6))return 131+mode;
        camera=clipped=false;
        if(mode==6){
            video_stop=true;
            refresh(popup,&state);
            if(cancelled || state.closing)return 139;
            video_stop=false;
        }
        if(mode!=5)report_status(&state,event);
        if(mode==2 && cancelled)return 140;
#ifdef OASIS_PRESENT109
        const bool must_close=shown;
#else
        const bool must_close=false; // Control misses the successful frame between ticks.
#endif
        if(cancelled!=must_close || (state.manual_stream==Ended)!=must_close)return 141+mode;
        if(must_close){
            report_status(&state,I30_USB_CONNECTING);
            refresh(popup,&state);
            if(!state.closing || visible || destroyed || !manual_hold)return 148;
            exited=true;
            refresh(popup,&state);
            if(!destroyed)return 149;
        }
    }
    releases=0;
    return 0;
}
#endif

static int worker_exit_status()
{
    static const uint32_t waits[] = {CE_WAIT_TIMEOUT, CE_WAIT_OBJECT_0, UINT32_MAX};
    for (unsigned driver = 0; driver < 2; ++driver) {
        driver_available = driver != 0;
        for (unsigned index = 0; index < sizeof(waits) / sizeof(waits[0]); ++index) {
            state = {};
            state.status = I30_USB_WAITING;
            state.cancel = cancel;
            state.automatic = true;
            state.automatic_budget = 0;
            state.references = 2;
            automatic_failures = 0;
            project_calls = 0;
            cancelled = waits[index] == CE_WAIT_OBJECT_0;
            cancel_wait_failed = waits[index] == UINT32_MAX;
            const bool live = waits[index] == CE_WAIT_TIMEOUT;
            run_usb(&state);
            if (state.references != 1 || project_calls != driver ||
                state.status != (live ? I30_USB_UNAVAILABLE : I30_USB_WAITING) ||
                state.failure_counted != live || state.automatic_budget != int(live) || automatic_failures)
                return 30 + 3 * driver + index;
            retire_automatic_budget(&state);
            if (automatic_failures != int(live))
                return 43;
        }
    }
    driver_available = cancel_wait_failed = false;
    return 0;
}

static int late_status_on_retiring_projection()
{
    Projection retiring = {};
    retiring.automatic = true;
    retiring.cancel = cancel;
    retiring.status = I30_USB_WAITING;
    active = false;
    automatic_failures = 0;

    // The worker reads the old budget just before the UI retires it.
    retire_at_budget_commit = &retiring;
    report_status(&retiring, I30_USB_VERSION_FAILED);
    if (retire_at_budget_commit || retiring.automatic_budget != retired_failure_budget ||
        automatic_failures || retiring.status != I30_USB_VERSION_FAILED || cancelled)
        return 36;

    Projection next = {};
    next.automatic = true;
    next.automatic_budget = automatic_failures;
    next.cancel = cancel;
    report_status(&next, I30_USB_VERSION_FAILED);
    if (next.automatic_budget != 1 || cancelled)
        return 37;
    retire_automatic_budget(&next);
    retiring.picture_ready = 1;
    report_status(&retiring, I30_USB_MEDIA);
    if (automatic_failures != 1 || retiring.automatic_budget != retired_failure_budget)
        return 44;

    // A successful current projection resets the carried count. If it
    // retires at the reset CAS, the old report must not clear that count.
    Projection current = {};
    current.automatic = true;
    current.automatic_budget = automatic_failures;
    current.cancel = cancel;
    current.picture_ready = 1;
    retire_at_budget_commit = &current;
    report_status(&current, I30_USB_MEDIA);
    if (retire_at_budget_commit || automatic_failures != 1)
        return 45;

    // A live current worker still resets on a picture and is suspended
    // after the existing two consecutive failed attempts.
    next.automatic_budget = automatic_failures;
    next.picture_ready = 1;
    report_status(&next, I30_USB_MEDIA);
    if (next.automatic_budget || cancelled)
        return 46;
    next.picture_ready = 0;
    report_status(&next, I30_USB_CONNECTING);
    report_status(&next, I30_USB_VERSION_FAILED);
    if (next.automatic_budget != 1 || cancelled)
        return 47;
    report_status(&next, I30_USB_CONNECTING);
    report_status(&next, I30_USB_VERSION_FAILED);
    if (next.automatic_budget != auto_failure_limit || !cancelled)
        return 48;
    next.worker = worker;
    close_projection(popup, &next);
    if (!next.closing || next.automatic_budget != retired_failure_budget ||
        automatic_failures != auto_failure_limit)
        return 49;
    automatic_failures = 0;
    cancelled = false;
    return 0;
}

static int retire_budget_at_window_boundaries()
{
    automatic_failures = 0;
    start(true, true);
    state.worker = nullptr;
    state.references = 1;
    state.automatic_budget = retired_failure_budget;
    create_thread_calls = 0;
    exited = true;
    refresh(popup, &state);
    if (create_thread_calls != 1 || !state.closing || !destroyed || !cancelled ||
        state.references != 1 || state.automatic_budget != retired_failure_budget ||
        automatic_failures != 1)
        return 50;

    start(true, false);
    state.references = 2;
    window_state = &state;
    window_proc(popup, wm_destroy, 0, 0);
    if (window_state || state.closing || !cancelled || state.references != 1 ||
        state.automatic_budget != retired_failure_budget || automatic_failures != 1)
        return 51;

    Projection next = {};
    next.automatic = true;
    next.automatic_budget = retired_failure_budget;
    next.references = 1;
    next.status = I30_USB_WAITING;
    next.map = map;
    next.cancel = cancel;
    next.video = video;
    next.video_stopped = stopped;
    cancelled = false;
    thread_starts = true;
    refresh(popup, &next);
    thread_starts = false;
    report_status(&state, I30_USB_VERSION_FAILED);
    if (next.worker != worker || next.references != 2 || create_thread_calls != 2 ||
        automatic_failures != 1 || next.automatic_budget != 1)
        return 52;
    report_status(&next, I30_USB_VERSION_FAILED);
    if (!cancelled || next.automatic_budget != auto_failure_limit)
        return 53;
    automatic_failures = 0;
    return 0;
}

extern "C" int exercise()
{
#ifdef CHECK_A011_BURST
    // Same eight drags as check_a011_burst. Exercise the real producer and
    // reader independently of the synthetic receiver's IPC timing model.
    start(false,true);
    window_state=&state;
    state.picture_ready=1;
    refresh(popup,&state);
    auto read=[](){return uint32_t(window_proc(popup,I30_TOUCH_MESSAGE,I30_TOUCH_READ,0));};
    if(!window_proc(popup,I30_TOUCH_MESSAGE,I30_TOUCH_ENABLE,0) ||
       read()!=I30_TOUCH_RESET || read()!=I30_TOUCH_EMPTY)return 151;
    const unsigned messages[]={wm_lbuttondown,wm_mousemove,wm_mousemove,wm_lbuttonup};
    const unsigned actions[]={I30_TOUCH_DOWN,I30_TOUCH_MOVE,I30_TOUCH_MOVE,I30_TOUCH_UP};
    const unsigned dx[]={0,20,45,45};
#ifndef CHECK_A011_MOVES
    for(unsigned i=0;i<8;++i)for(unsigned j=0;j<4;++j){
        const unsigned x=40+85*i+dx[j],y=70+40*i;
        window_proc(popup,messages[j],0,(y<<16)|x);
    }
    if(state.touch_count!=32 || state.touch_pressed || state.touch_reset)return 152;
    for(unsigned i=0;i<8;++i)for(unsigned j=0;j<4;++j){
        const unsigned value=read();
        if(I30_TOUCH_ACTION(value)!=actions[j] || I30_TOUCH_X(value)!=40+85*i+dx[j] ||
           I30_TOUCH_Y(value)!=70+40*i)return 153;
    }
    if(read()!=I30_TOUCH_EMPTY || state.touch_count)return 154;
#else
    auto take=[](){return uint32_t(window_proc(popup,I30_TOUCH_MESSAGE,I30_TOUCH_READ,MOVE_PAIR_REQUEST));};
#ifdef CHECK_A011_WIDE
    auto wide=[](){return uint32_t(window_proc(popup,I30_TOUCH_MESSAGE,I30_TOUCH_READ,MOVE_SWIPE_REQUEST));};
    // Two moves straddling slot 31. Never consume the following UP.
    for(unsigned i=0;i<8;i++){
        unsigned x=400,y=241;
        int step=(i&1) ? -33 : 32;
        unsigned nx=x+((i&2) ? 0 : step),ny=y+((i&2) ? step : 0);
        state.touch_head=30;
        window_proc(popup,wm_lbuttondown,0,(240<<16)|390);
        window_proc(popup,wm_mousemove,0,(y<<16)|x);
        window_proc(popup,wm_mousemove,0,(ny<<16)|nx);
        window_proc(popup,wm_lbuttonup,0,(ny<<16)|nx);
        if(state.touch_count!=4 || I30_TOUCH_ACTION(read())!=I30_TOUCH_DOWN)return 181;
        unsigned first=(I30_TOUCH_MOVE<<19)|(y<<10)|x;
        unsigned second=(I30_TOUCH_MOVE<<19)|(ny<<10)|nx;
        if(i<4){
            uint32_t one=0,two=0;
            uint32_t packed=wide();
            if((packed>>30)!=1 || !unpack_swipe(packed,&one,&two) ||
               one!=first || two!=second || state.touch_count!=1)return 182;
        }else if(take()!=first || state.touch_count!=2 || wide()!=second)return 183;
        if(wide()!=((I30_TOUCH_UP<<19)|(ny<<10)|nx) || state.touch_count || wide())return 184;
    }
    window_proc(popup,wm_lbuttondown,0,(80<<16)|30);
    window_proc(popup,wm_mousemove,0,(80<<16)|40);
    window_proc(popup,wm_mousemove,0,(80<<16)|95);
    if(I30_TOUCH_ACTION(read())!=I30_TOUCH_DOWN)return 185;
    camera=true;
    if(wide()!=I30_TOUCH_RESET || state.touch_count)return 186;
    camera=false;
    window_proc(popup,wm_lbuttonup,0,(80<<16)|95);
    if(wide()!=I30_TOUCH_EMPTY)return 187;
#else
    // The two MOVE records straddle the ring boundary.
    state.touch_head=30;
    for(unsigned i=0;i<8;++i)for(unsigned j=0;j<4;++j)
        window_proc(popup,messages[j],0,((70+40*i)<<16)|(40+85*i+dx[j]));
    if(state.touch_count!=32)return 171;
    for(unsigned i=0;i<8;++i){
        uint32_t values[4]={read(),0,0,0};
        if(!unpack_moves(take(),values+1,values+2))return 172;
        values[3]=take();
        for(unsigned j=0;j<4;++j)
            if(I30_TOUCH_ACTION(values[j])!=actions[j] || I30_TOUCH_X(values[j])!=40+85*i+dx[j] ||
               I30_TOUCH_Y(values[j])!=70+40*i)return 173;
    }
    if(state.touch_count || take()!=I30_TOUCH_EMPTY)return 174;
    // An out-of-range delta stays in the queue, and UP is never consumed by a MOVE.
    window_proc(popup,wm_lbuttondown,0,0);
    window_proc(popup,wm_mousemove,0,1);
    window_proc(popup,wm_mousemove,0,(479<<16)|799);
    window_proc(popup,wm_lbuttonup,0,(479<<16)|799);
    if(I30_TOUCH_ACTION(take())!=I30_TOUCH_DOWN || take()!=((I30_TOUCH_MOVE<<19)|1) ||
       state.touch_count!=2 || take()!=((I30_TOUCH_MOVE<<19)|(479<<10)|799) ||
       I30_TOUCH_ACTION(take())!=I30_TOUCH_UP || state.touch_count)return 175;
    window_proc(popup,wm_lbuttondown,0,0);
    window_proc(popup,wm_mousemove,0,(32<<16)|32);
    window_proc(popup,wm_mousemove,0,0);
    if(I30_TOUCH_ACTION(take())!=I30_TOUCH_DOWN)return 176;
    camera=true;
    if(take()!=I30_TOUCH_RESET || state.touch_count)return 177;
    camera=false;
    window_proc(popup,wm_lbuttonup,0,0);
    if(take()!=I30_TOUCH_EMPTY)return 178;
    uint32_t a=0,b=0;
    for(unsigned k=0;k<4;++k){
        unsigned origin=(I30_TOUCH_MOVE<<19)|(32<<10)|32;
        unsigned dst=(I30_TOUCH_MOVE<<19)|((k&1?63:0)<<10)|(k&2?63:0);
        if(!unpack_moves(pair_moves(origin,dst),&a,&b) || a!=origin || b!=dst)return 179;
    }
    if(unpack_moves(0x80000000u,&a,&b) || unpack_moves(0xffffffffu,&a,&b) ||
       unpack_moves(I30_TOUCH_RESET,&a,&b))return 180;
#endif
#endif
    // A handoff while pressed must not leak a prior contact to a resumed session.
    window_proc(popup,wm_lbuttondown,0,(70<<16)|40);
    if(state.touch_count!=1 || !state.touch_pressed)return 155;
    if(window_proc(popup,O62_MESSAGE,O62_KEY,1)!=O62_HANDLED || !state.parked62 ||
       state.touch_count || !state.touch_await_up || read()!=I30_TOUCH_RESET)return 156;
    if(window_proc(popup,O62_MESSAGE,O62_RESUME,1)!=O62_HANDLED)return 157;
    if(!window_proc(popup,I30_FIRST_PICTURE_MESSAGE,0,0) || !visible)return 158;
    window_proc(popup,wm_mousemove,0,(80<<16)|80);
    window_proc(popup,wm_lbuttonup,0,(80<<16)|80);
    if(state.touch_count || state.touch_await_up || state.touch_pressed)return 159;
    return 0;
#endif
#ifdef CHECK_A011_MISSING_ROUTE
    // R1-R5 built the map caller but omitted the projection message handler.
    // A valid request reaches DefWindowProc without parking the picture.
    start(false,true);
    window_state=&state;
    state.picture_ready=1;
    refresh(popup,&state);
    tick+=500;
    if(!visible || window_proc(popup,O62_MESSAGE,O62_KEY,1)!=0 || !visible ||
       cancelled || state.closing || state.status!=I30_USB_MEDIA)return 119;
    return 0;
#endif
#ifdef OASIS_CHECK79
    // Exercise the real window procedure, including owner and display gates.
    start(false,true);
    window_state=&state;
    state.picture_ready=1;
    refresh(popup,&state);
    for(unsigned i=0;i<16;++i){
        tick+=500;
        if(!visible || window_proc(popup,O62_MESSAGE,O62_KEY,42))return 101;
        if(window_proc(popup,O62_MESSAGE,O62_KEY,1)!=O62_HANDLED)return 102;
        if(visible || !state.parked62 || state.picture_ready)return 103;
        if(window_proc(popup,O62_MESSAGE,O62_QUERY,1)!=O62_PARKED)return 104;
        // A late picture while parked must not reveal AA or close the worker.
        video_stop=true;
        if(window_proc(popup,I30_FIRST_PICTURE_MESSAGE,0,0)||state.picture_ready)return 113;
        tick+=45000;
        refresh(popup,&state);
        if(visible || cancelled || state.closing || state.video_stop_pending)return 105;
        camera=true;
        if(window_proc(popup,O62_MESSAGE,O62_RESUME,1) || !state.parked62)return 106;
        camera=false;
        cancel_wait_failed=true;
        if(window_proc(popup,O62_MESSAGE,O62_RESUME,1) || !state.parked62)return 107;
        cancel_wait_failed=false;
#ifdef OASIS_TRANSITION83
        // Worker may have ended before its exit notification was dispatched.
        exited=true;
        if(window_proc(popup,O62_MESSAGE,O62_RESUME,1) || !state.parked62)return 116;
        exited=false;
        stop_during_visibility=true;
        int resumed=window_proc(popup,O62_MESSAGE,O62_RESUME,1);
        if(!cancelled || resumed || !state.parked62 || visible)return 115;
        stop_during_visibility=false;
        cancelled=false;
#endif
        video_stop=false;
        if(window_proc(popup,O62_MESSAGE,O62_RESUME,1)!=O62_HANDLED)return 108;
        if(visible || state.picture_ready || state.parked62)return 109;
        if(window_proc(popup,O62_MESSAGE,O62_RESUME,1))return 110;
        refresh(popup,&state);
        if(visible || state.closing || cancelled)return 111;
        if(!window_proc(popup,I30_FIRST_PICTURE_MESSAGE,0,0))return 114;
        if(!visible || state.worker!=worker || state.cancel!=cancel ||
           state.status!=I30_USB_MEDIA || state.resume_waiting)return 112;
    }
    return 0;
#endif
#ifdef OASIS_OWNER54
    start(false,true);
    covered = video_stop = true;
    refresh(popup, &state);
    tick += 45000;
    refresh(popup, &state);
    if (state.closing || visible || cancelled || state.video_stop_pending ||
        !state.resume_picture) return 94;
    covered = false;
    refresh(popup,&state);
    if (!state.video_stop_pending || state.video_stopped_since!=tick) return 95;
    tick += stopped_video_grace_ms-1;
    refresh(popup,&state);
    if (state.closing || visible || cancelled) return 96;
    video_stop=false;
    state.picture_ready=1;
    refresh(popup,&state);
    if (!visible || state.closing || state.video_stop_pending) return 97;
#endif
#ifdef CHECK_PRESENT109
    if (const int result=between_refresh109()) return result;
#endif
    if (const int result = retire_budget_at_window_boundaries())
        return result;
    if (const int result = worker_exit_status())
        return result;
    if (const int result = late_status_on_retiring_projection())
        return result;
#ifdef I30_DDRAW_RECHECK_TRIAL
    start(false, true);
    state.ddraw_active = true;
    state.ddraw_yield = release;
    recheck_ddraw(popup, &state, 0, 0);
    if (releases || !state.ddraw_active) return 11;
    camera = true;
    recheck_ddraw(popup, &state, 1, 0);
    recheck_ddraw(popup, &state, 0, 1);
    if (releases || !state.ddraw_active) return 12;
    recheck_ddraw(popup, &state, 0, 0);
    recheck_ddraw(popup, &state, 0, 0);
    if (releases != 1 || state.ddraw_active) return 13;
    camera = false;
    state.ddraw_active = true;
    recheck_ddraw(popup, &state, 0, 0);
    if (releases != 1 || !state.ddraw_active) return 14;
    clipped = true;
    recheck_ddraw(popup, &state, 0, 0);
    if (releases != 2 || state.ddraw_active) return 15;
    clipped = false;
#endif
    const I30UsbProjectionStatus terminal[] = {
        I30_USB_VERSION_FAILED, I30_USB_MEDIA_FAILED, I30_USB_RECONNECT, I30_USB_UNAVAILABLE
    };
    for (auto status : terminal) {
        start(false, false);
        report_status(&state, status);
        refresh(popup, &state);
        if (state.closing || cancelled || !visible) return 1;
        start(false, true);
        active = false; // The driver cleared VideoActive before the listener reported failure.
        report_status(&state, status);
        refresh(popup, &state);
        if (!cancelled || visible || !state.closing || destroyed || !manual_hold) return 2;
        exited = true;
        refresh(popup, &state);
        if (!destroyed) return 3;
    }
    start(false, true);
    active = false;
    report_status(&state, I30_USB_MEDIA_FAILED);
    report_status(&state, I30_USB_CONNECTING);
    refresh(popup, &state);
    if (!cancelled || visible || !state.closing) return 4;
    start(true, true);
    active = false;
    report_status(&state, I30_USB_RECONNECT);
    refresh(popup, &state);
    if (cancelled || state.closing || visible) return 5;
    start(false, true);
    camera = video_stop = true;
    refresh(popup, &state);
    tick += 45000;
    refresh(popup, &state);
    if (state.closing || visible || cancelled || !state.resume_picture) return 6;
    camera = false;
    refresh(popup, &state);
    tick += stopped_video_grace_ms - 1;
    refresh(popup, &state);
    if (state.closing || visible || cancelled) return 7;
    video_stop = false;
    state.picture_ready = 1;
    refresh(popup, &state);
    if (state.closing || !visible || cancelled) return 8;
    start(false, true);
    camera = true;
    refresh(popup, &state);
    active = false;
    report_status(&state, I30_USB_VERSION_FAILED);
    refresh(popup, &state);
    if (!cancelled || visible || !state.closing) return 9;
#ifdef OASIS_GRACE19
#ifdef OASIS_RECHECK55
    start(false,true);
    active=false;
    video_stop=true;
    refresh(popup,&state);
    tick+=stopped_video_grace_ms;
    resume_on_event=true;
    refresh(popup,&state);
    resume_on_event=false;
    if(exits || state.closing || cancelled || manual_hold || state.video_stop_pending)return 57;
    refresh(popup,&state);
    if(!visible || state.draining)return 58;
#endif
#ifdef OASIS_CLAIM56
    Return56 reveal{};
    if (!defer_return56(&reveal,1,0xfffffff0u) || !defer_return56(&reveal,1,564) ||
        defer_return56(&reveal,0,565) || reveal.pending) return 101;
    if (!defer_return56(&reveal,1,693) || !defer_return56(&reveal,1,1342) ||
        defer_return56(&reveal,1,1343) || reveal.pending) return 102;
    // Worker takes the token after the last manual STOP read, before UI claim.
    start(false,true);
    active=false;
    video_stop=issued56=after_check56=true;
    refresh(popup,&state);
    tick+=stopped_video_grace_ms;
    refresh(popup,&state);
    after_check56=false;
    if (!accepted56 || issued56 || exits || state.closing || manual_hold || state.draining) return 98;
    // Opposite ordering: a worker preempting SetEvent must NOT claim a restart.
    accepted56=false;
    issued56=after_claim56=true;
#endif
    if (exits) return 20;
#ifdef OASIS_EXIT55
    if (trace55) return 55;
#endif
    start(false, true);
    active = false;
    video_stop = true;
    refresh(popup, &state);
    tick += stopped_video_grace_ms;
    refresh(popup, &state);
    if (exits != 1 || visible || cancelled || !state.draining) return 21;
#ifdef OASIS_EXIT55
    if (trace55!=12) return 56;
#ifdef OASIS_CLAIM56
    if (accepted56 || issued56 || !video_stop) return 99;
    after_claim56=false;
#endif
#endif
    tick += 599;
    refresh(popup, &state);
    if (cancelled || visible) return 22;
    ++tick;
    refresh(popup, &state);
    if (!cancelled || visible || exits != 1) return 23;
    start(false, true);
    user_exit(popup, &state);
    if (exits != 2 || cancelled || visible) return 24;
    camera = true;
    refresh(popup, &state);
    if (!cancelled || visible || exits != 2) return 25;
    start(false, true);
    camera = true;
    user_exit(popup, &state);
    if (exits != 2 || visible || !cancelled) return 26;
#endif
    return 0;
}
