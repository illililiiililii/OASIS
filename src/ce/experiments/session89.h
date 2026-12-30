/* Manual PC Home launches only. All four HWNDs belong to the UI thread.
 * The stock shot, map renderer and projection owner need not be the same.
 * Capture once at launch. Never resolve a substitute while parked. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_RENDER89) || !defined(OASIS_LAUNCH81) || !defined(OASIS_SNAPSHOT80)
#error Session observation requires the PC Home launch and display guards
#endif
typedef struct {
    CE_HANDLE shot, render, projection, owner;
    unsigned gui;
    uint32_t pid;
    const CE_WCHAR *reason;
#ifdef OASIS_REENTRY110
    unsigned app,phase,started;
    CE_HANDLE fresh;
#endif
} Session89;
#ifdef OASIS_REENTRY110
_Static_assert(sizeof(Session89)==44,"session110 PE reservation");
static unsigned map_app110(CE_HANDLE map);
#else
_Static_assert(sizeof(Session89)==28,"session89 PE reservation");
#endif
extern Session89 session89;

static int reject89(const CE_WCHAR *reason)
{
    if(session89.reason!=reason){
        session89.reason=reason;
        OutputDebugStringW(reason);
    }
    return 0;
}

static int belongs89(CE_HANDLE window, unsigned gui, uint32_t pid)
{
    uint32_t process=0;
    return window && gui && pid && GetWindowThreadProcessId(window,&process)==gui && process==pid;
}

static void remember89(CE_HANDLE map)
{
    Session89 *s=&session89;
    s->projection=0;
    s->reason=0;
#ifdef OASIS_REENTRY110
    s->app=s->phase=0;
    s->fresh=0;
#endif
    CE_HANDLE w=FindWindowW(projection_class,0);
    CE_HANDLE render=stock_home_map_window();
    CE_HANDLE owner=w?GetWindow(w,4):0;
    uint32_t pid=0;
    unsigned gui=map?GetWindowThreadProcessId(map,&pid):0;
    if(!w || !owner || !render || render==w || owner==w || map==w ||
       !belongs89(w,gui,pid) || !belongs89(owner,gui,pid) || !belongs89(render,gui,pid)){
        reject89(L"O89 launch windows\r\n");
        return;
    }
    if(stock_home_current_window()!=map || stock_home_active_shot()!=12 ||
       stock_home_tpeg_visible() || !i30_stock_display_safe() ||
       FindWindowW(projection_class,0)!=w || GetWindow(w,4)!=owner ||
       stock_home_map_window()!=render){
        reject89(L"O89 launch changed\r\n");
        return;
    }
#ifdef OASIS_REENTRY110
    s->app=map_app110(map);
#endif
    s->shot=map;
    s->render=render;
    s->owner=owner;
    s->gui=gui;
    s->pid=pid;
    s->projection=w;
    OutputDebugStringW(L"O89 launch saved\r\n");
}

static int surface89(CE_HANDLE w,int sibling)
{
    CeRect bounds;
    CePoint p={0,0};
    return IsWindowVisible(w) && GetClientRect(w,&bounds) && full_map_client(bounds) &&
           ClientToScreen(w,&p) && !p.y && (!p.x || (sibling && p.x==SCREEN_WIDTH));
}

#ifdef OASIS_WITNESS108
#if !defined(OASIS_TRACE100) || !defined(OASIS_MAPCLOCK72)
#error Requires the PC map clock and identity observer
#endif
static void witness108(CE_HANDLE map,CE_HANDLE owner,CE_HANDLE w,unsigned gui,uint32_t pid);
#endif

#ifdef OASIS_REENTRY110
static int match110(const Session89 *s,CE_HANDLE map, CE_HANDLE owner, CE_HANDLE w, unsigned gui, uint32_t pid)
{
#else
static int split_owner89(CE_HANDLE map, CE_HANDLE owner, CE_HANDLE w, unsigned gui, uint32_t pid)
{
    Session89 *s=&session89;
#endif
    CE_HANDLE render=s->render;
    if(!w || s->projection!=w || s->shot!=map || s->owner!=owner ||
       s->gui!=gui || s->pid!=pid || !render || !map || !owner || owner==map)
    {
#ifdef OASIS_TRACE100
        /* PC-only. Report the first differing field, never window IDs or PIDs.
           The launch snapshot and all rejection conditions stay unchanged. */
        const CE_WCHAR *detail=s->projection!=w ? L"O100 projection\r\n" :
                        s->shot!=map ? L"O100 shot\r\n" :
                        s->owner!=owner ? L"O100 owner\r\n" :
                        s->gui!=gui ? L"O100 thread\r\n" :
                        s->pid!=pid ? L"O100 process\r\n" :
                        L"O100 missing\r\n";
        /* Existing NAVI recovery and viewer rely on the original event. */
        if(s->reason!=detail) {
            OutputDebugStringW(L"O89 identity\r\n");
#ifdef OASIS_WITNESS108
            if (s->shot!=map) witness108(map,owner,w,gui,pid);
#endif
        }
        return reject89(detail);
#else
        return reject89(L"O89 identity\r\n");
#endif
    }
    CE_HANDLE front=GetForegroundWindow();
    if(front!=map && !(home_state.active && home_state.map==map &&
                       home_state.panel && front==home_state.panel))
        return reject89(L"O89 foreground\r\n");
    if(stock_home_current_window()!=map || stock_home_map_window()!=render ||
       !belongs89(owner,gui,pid) || !belongs89(render,gui,pid) || IsWindowVisible(w))
        return reject89(L"O89 changed\r\n");
    CePoint p={0,0};
    CeRect bounds;
    if(!GetClientRect(map,&bounds) || bounds.left || bounds.top || bounds.right || bounds.bottom ||
       !ClientToScreen(map,&p) || p.x || p.y)
        return reject89(L"O89 shot bounds\r\n");
    if(!surface89(render,1))return reject89(L"O89 renderer bounds\r\n");
    if(!surface89(owner,owner==render))return reject89(L"O89 owner bounds\r\n");
    if(event61(L"OASIS.61.Service")!=1 || stock_home_active_shot()!=12 ||
       stock_home_tpeg_visible() || GetForegroundWindow()!=front ||
       stock_home_current_window()!=map || stock_home_map_window()!=render ||
       FindWindowW(projection_class,0)!=w || GetWindow(w,4)!=owner ||
       IsWindowVisible(w) || s->projection!=w || !i30_stock_display_safe())
        return reject89(L"O89 final\r\n");
    return 1;
}

#ifdef OASIS_REENTRY110
static int split_owner89(CE_HANDLE map, CE_HANDLE owner, CE_HANDLE w, unsigned gui, uint32_t pid)
{
    return match110(&session89,map,owner,w,gui,pid);
}
#endif
