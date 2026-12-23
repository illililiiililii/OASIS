/* GDdNavi Other tab. Reuse the added CLOCK row and its stock command.
 * Never retain the OEM list pointer or open over another owner. */
H GetCapture(void);
int16_t GetKeyState(int);
H WindowFromPoint(CePoint);
static int owns55(void){
    return stock_home_active_shot()==CLOCK_SETTINGS_SHOT &&
           settings_owner63(home_state.clock_owner);
}
#ifndef OASIS_SETTINGS63
static int hit55(int32_t xy){
    int x=(int16_t)xy,y=(int16_t)((uint32_t)xy>>16);
    if(x<0 || x>=800 || y<0 || y>=480)return 0;
    if(y<76)return x>=626 ? 6:0;
    return x>=36 && x<764 && y>=84 && y<454 ? (y-84)/74+1 : 0;
}
#endif
static void native_change55(int action){
    HomeState *h=&home_state;
#ifdef OASIS_HOME62
    if(!owns55() || !save_guard62()){
#else
    if(!owns55() || !allowed55() || settings55.thread){
#endif
        h->setting_error=1;
        return;
    }
    h->setting_error=0;
    if(action==1)clock_change(!h->clock_home);
    if(action==2){
#ifdef OASIS_HOME62
        toggle_startup();
#else
        if(startup55()==(int)h->prefer_home)toggle_startup();
        else h->setting_error=1;
#endif
    }
    if(action>=3 && action<=5){
        U i=action-3;
        h->setting_error=!toggle_option54(i,h->options[i]);
        options54();
    }
}
#ifdef OASIS_SETTINGS63
#include "settings63.h"
#endif
static int32_t native_proc55(CE_HANDLE w,uint32_t msg,uint32_t wp,int32_t lp){
    HomeState *h=&home_state;
    if(msg==WM_PAINT){
        HomePaint ps;
        H dc=BeginPaint(w,&ps);
        if(!dc)return 0;
#ifdef OASIS_SETTINGS63
        paint63(dc);
#else
        static const W *const labels[]={L"시계 버튼 기능",L"시작 화면",L"USB 연결 시 Android Auto",
                                        L"시동 시 Android Auto",L"Android Auto 소리 출력"};
        i30_ui_fill(dc,(CeRect){0,0,800,480},I30_UI_BACKGROUND);
        i30_ui_fill(dc,(CeRect){0,0,800,72},I30_UI_HEADER);
        i30_ui_text(dc,h->clock_body,L"OASIS 설정",(CeRect){36,0,348,72},I30_UI_TEXT,0);
        if(h->setting_error || h->clock_save_failed)
            i30_ui_text(dc,h->clock_body,L"저장 확인 필요",(CeRect){364,0,616,72},I30_UI_WARNING,I30_UI_CENTER);
        paint_action_surface(dc,(CeRect){636,10,766,62},h->clock_pressed==6,0);
        i30_ui_text(dc,h->clock_body,L"완료",(CeRect){636,10,766,62},I30_UI_TEXT,I30_UI_CENTER);
        for(int i=0;i<5;i++){
            int top=84+i*74;
            int value=i==0?(int)h->clock_home:i==1?(int)h->prefer_home:h->options[i-2];
            const W *caption=value<0?L"확인 필요":i==0?(value?L"홈 화면":L"시계"):
                i==1?(value?L"홈":L"지도"):i==4?(value?L"USB":L"Bluetooth"):(value?L"자동":L"수동");
            i30_ui_rounded(dc,(CeRect){36,top+2,764,top+72},h->clock_pressed==i+1?0x704326:0x311e10);
            i30_ui_text(dc,h->clock_body,labels[i],(CeRect){60,top,478,top+74},I30_UI_TEXT,0);
            i30_ui_text(dc,h->clock_body,caption,(CeRect){523,top,745,top+74},0xffd582,I30_UI_CENTER);
        }
#endif
        EndPaint(w,&ps);
        return 0;
    }
#ifdef OASIS_CHIME66
    if(msg==WM_DESTROY || msg==WM_CANCELMODE || msg==8)cancel66();
#endif
    if(msg==WM_DESTROY && h->clock_settings==w){
#ifdef OASIS_SETTINGS63
        detach55();
        h->settings_open=0;
        h->setting_error=0;
#endif
        h->clock_settings=0;
        h->clock_owner=0;
        h->clock_pressed=0;
        if(h->clock_body)DeleteObject(h->clock_body);
        h->clock_body=0;
        return 0;
    }
    if(msg==WM_MOUSEACTIVATE)return 3;
#ifdef OASIS_CHIME66
    /* Let a drag out cancel the original hit, even if UP moves back in. */
    if(msg==WM_MOUSEMOVE && h->clock_pressed && hit55(lp)!=h->clock_pressed){
        h->clock_pressed=0;
        settings55.taps=0;
        InvalidateRect(w,0,0);
        return 0;
    }
#endif
    if(msg==WM_DOWN || msg==WM_UP || msg==WM_CANCELMODE || msg==WM_CAPTURECHANGED){
        int action=hit55(lp),prior=h->clock_pressed;
        if (msg==WM_DOWN) OutputDebugStringW(L"O55 down\r\n");
        if (msg==WM_UP) OutputDebugStringW(L"O55 up\r\n");
        h->clock_pressed=msg==WM_DOWN && owns55()?action:0;
#ifdef OASIS_CHIME66
        if((msg==WM_DOWN && action!=2) || (msg==WM_UP && (!owns55() || prior!=action)))settings55.taps=0;
#endif
        if(msg==WM_UP && action && prior==action && owns55()){
#ifdef OASIS_SETTINGS63
            select63(action);
            if(h->clock_settings!=w)return 0;
#else
            if(action==6){DestroyWindow(w);return 0;}
            native_change55(action);
#endif
        }
#ifdef OASIS_CHIME66
        /* Don't queue fourteen full settings repaints for the version label. */
        if(h->settings_open==INFO63 && action==2)return 0;
#endif
        InvalidateRect(w,0,0);
        return 0;
    }
    return DefWindowProcW(w,msg,wp,lp);
}

static void native_open55(H owner){
    static const W name[]=L"I30.OASIS.Settings.55";
    HomeState *h=&home_state;
    if(h->active || h->clock_settings || !settings_owner63(owner))return;
    H mod=GetModuleHandleW(0);
    HomeWindowClass cls={0,native_proc55,0,0,mod,0,0,0,0,name};
    if(!RegisterClassW(&cls) && GetLastError()!=1410U)return;
    options54();
    h->prefer_home=selected_startup();
    h->setting_error=0;
    h->clock_owner=owner;
    if(!owns55())return;
    h->clock_body=i30_ui_font(0);
    if(!h->clock_body)return;
#ifdef OASIS_SETTINGS63
    page63(START63);
#endif
    h->clock_settings=CreateWindowExW(0x08000000U,name,L"",0x84000000U,0,0,800,480,owner,0,mod,0);
    if(!h->clock_settings){
#ifdef OASIS_SETTINGS63
        h->settings_open=0;
#endif
        DeleteObject(h->clock_body);
        h->clock_body=0;
    }else if(!owns55() || !SetWindowPos(h->clock_settings,0,0,0,800,480,0x250U))
        DestroyWindow(h->clock_settings);
}
