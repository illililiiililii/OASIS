/* PC-only. Renew the map entry after stock Other destroyed its old shot.
 * Never change ownership from a query, a resume or a pointer message. */
#if !defined(OASIS_SESSION89) || !defined(OASIS_BOUND79) || !defined(OASIS_TOUCH78)
#error Requires the guarded manual Home path
#endif

static void other110(void)
{
    Session89 *s=&session89;
    s->fresh=0;
    s->phase=0;
    if (s->projection && s->app && s->shot && s->owner && s->owner!=s->shot &&
        stock_home_active_shot()==CLOCK_SETTINGS_SHOT &&
        FindWindowW(projection_class,0)==s->projection &&
        GetWindow(s->projection,4)==s->owner && !IsWindowVisible(s->projection) &&
        belongs89(s->projection,s->gui,s->pid) && i30_stock_display_safe()){
        s->phase=1;
        OutputDebugStringW(L"O110 other\r\n");
    }
}

/* Called only from the stock map clock update after learn72 accepted it. */
static void learned110(CE_HANDLE map)
{
    Session89 *s=&session89;
    if(!s->phase)return;
    if(!map || map==s->shot || map==s->owner || map==s->render || map==s->projection ||
       s->app!=map_app110(map) || !belongs89(map,s->gui,s->pid) ||
       (s->fresh && s->fresh!=map)){
        s->phase=0;
        return;
    }
    if(!s->fresh){
        s->fresh=map;
        s->started=GetTickCount();
        s->phase=2;
        OutputDebugStringW(L"O110 map clock\r\n");
    }
}

static int idle110(const Session89 *s,CE_HANDLE map)
{
    uint32_t pid=0;
    return s->phase==2 && map && s->fresh==map && s->app && s->app==map_app110(map) &&
           GetTickCount()-s->started<=5000U && !home_state.active && !home_state.panel &&
           !home_state.entry && !home_state.entry_pressed && !home_state.pressed &&
           !home_state.settings_open && !home_state.clock_settings &&
           !home_state.gesture && !home_state.quick_input && !home_state.reopen_home &&
           !GetCapture() && !(GetKeyState(1)&0x8000) && !IsWindow(s->shot) &&
           !GetWindowThreadProcessId(s->shot,&pid) && IsWindow(map) &&
           belongs89(map,s->gui,s->pid) && belongs89(s->projection,s->gui,s->pid) &&
           GetForegroundWindow()==map && i30_stock_display_safe();
}

#ifdef OASIS_RETIRE112
static void retire112(Session89 *s)
{
    HomeState *h=&home_state;
    uint32_t pid=0;
    /* -1 explicitly cancels reopening Home. The outstanding repaint is
       addressed to the destroyed shot. Never forward it to a new window. */
    if(h->reopen_home==-1 && h->restore_map==s->shot && s->shot &&
       !IsWindow(s->shot) && !GetWindowThreadProcessId(s->shot,&pid)){
        h->restore_map=h->restore_input=0;
        h->reopen_home=0;
        h->clear_since=0;
        OutputDebugStringW(L"O112 retired repaint\r\n");
    }
}

static void explain112(Session89 *s)
{
    HomeState *h=&home_state;
    CE_WCHAR line[28];
    const unsigned reasons[]={
        !!h->active,!!h->panel,!!h->entry,!!h->entry_pressed,!!h->pressed,
        !!h->settings_open,!!h->clock_settings,!!h->gesture,!!h->quick_input,
        h->reopen_home<0,h->reopen_home>0,h->restore_map==s->shot,
        !!GetCapture(),!!(GetKeyState(1)&0x8000),!!IsWindow(s->shot),!IsWindow(s->fresh),
        GetForegroundWindow()!=s->fresh,stock_home_active_shot()!=12,
        s->app!=map_app110(s->fresh),!i30_stock_display_safe()
    };
    line[0]='O'; line[1]='1'; line[2]='1'; line[3]='2'; line[4]=' ';
    for(unsigned i=0;i<20;++i)line[5+i]=reasons[i]?'1':'0';
    line[25]='\r';line[26]='\n';line[27]=0;
    OutputDebugStringW(line);
}
#endif

static void idle_map110(void)
{
    Session89 *s=&session89;
    if(s->phase!=2)return;
    CE_HANDLE map=s->fresh;
    if(GetTickCount()-s->started>5000U || stock_home_active_shot()!=12){
#ifdef OASIS_RETIRE112
        explain112(s);
#endif
        s->phase=0;
        return;
    }
#ifdef OASIS_RETIRE112
    retire112(s);
#endif
    if(!idle110(s,map))return;
    /* Only the dead zero-size shot may change. Keep all launch identities
       and validate twice across the synchronous, read-only parked query. */
    Session89 next;
    next.shot=map;
    next.render=s->render;
    next.projection=s->projection;
    next.owner=s->owner;
    next.gui=s->gui;
    next.pid=s->pid;
    if(!match110(&next,map,next.owner,next.projection,next.gui,next.pid))return;
    s->phase=3;
    int reply=SendMessageW(next.projection,O62_MESSAGE,O62_QUERY,(int32_t)next.owner);
    if(s->phase!=3)return;
    s->phase=2;
    if(reply!=O62_PARKED || s->projection!=next.projection || s->render!=next.render ||
       s->owner!=next.owner || s->gui!=next.gui || s->pid!=next.pid ||
       !match110(&next,map,next.owner,next.projection,next.gui,next.pid) ||
       !idle110(s,map)){
#ifdef OASIS_RETIRE112
        OutputDebugStringW(L"O112 changed during query\r\n");
        explain112(s);
#endif
        s->phase=0;
        return;
    }
    touch78.window=0;
    touch78.service=-1;
    s->phase=0;
    s->shot=map;
    s->reason=0;
    OutputDebugStringW(L"O110 fresh entry\r\n");
}
