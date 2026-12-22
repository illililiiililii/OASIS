/* Included on the GDdNavi UI thread, after the existing option readers.
 * Pages 1..4 are Quick, Manage, Review and Status respectively. */
static void redraw55(void){
    InvalidateRect(home_state.panel,&header,0);
    InvalidateRect(home_state.panel,&radio_rect,0);
}
static void detach55(void){
    settings55.detached=1;
    if(!settings55.thread)settings55.status=0;
}
static void poll55(void){
    Settings55 *s=&settings55;
    if(!s->thread || WaitForSingleObject(s->thread,0)!=0)return;
    U rc=0;
    int ok=GetExitCodeThread(s->thread,&rc);
    if(!CloseHandle(s->thread))return;
    s->thread=0;
    if(s->detached || !home_state.active || home_state.settings_open!=2){
        s->status=0;
        return;
    }
    s->status=ok && rc>=USB55_MEDIA && rc<=USB55_PREVIEW ? rc : USB55_READ;
    if(s->status==USB55_PREVIEW){
        options54();
        home_state.pressed=0; /* a finger resting on Load cannot apply anything */
        home_state.settings_open=3;
    }
    redraw55();
}

static int startup55(void){
    CE_HANDLE key;
    int32_t opened=RegOpenKeyExW(HOME_USER_REGISTRY,startup_key,0,0,&key);
    if(opened)return opened==2 ? 1 : -1;
    U type=0, v=2, size=sizeof(v);
    int32_t q=RegQueryValueExW(key,startup_value,0,&type,&v,&size);
    if(RegCloseKey(key))return -1;
    if(q==2)return 1;
    return !q && size==sizeof(v) && type==REG_DWORD && v<2 ? (int)v : -1;
}

static int value55(U row){
    const Preferences54 *p=&settings55.data;
    return row==0 ? p->home : row==1 ? p->on_attach : row==2 ? p->on_boot : p->usb_audio;
}

static void manage55(U row){
    HomeState *h=&home_state;
    Settings55 *s=&settings55;
    if(s->thread || row>3)return;
    h->setting_error=0;
    if(h->settings_open==3){
        /* Explicit per-setting import. Never replay a whole profile on attach.
         * Only use the validated in-memory preview, even after a media swap. */
        int current=row ? h->options[row-1] : (int)h->prefer_home;
        if(current<0 || s->status!=USB55_PREVIEW || !allowed55() ||
           startup55()!=(int)h->prefer_home)h->setting_error=1;
        else if(value55(row)!=current){
            if(row)h->setting_error=!toggle_option54(row-1,current);
            else toggle_startup();
        }
        options54();
    } else if(h->settings_open==4 || row==3){
        h->settings_open=h->settings_open==4 ? 2 : 1;
        options54();
    } else if(row==2){
        h->settings_open=4;
    } else {
        options54();
        if(!row && (startup55()!=(int)h->prefer_home ||
            h->options[0]<0 || h->options[1]<0 || h->options[2]<0)){
            h->setting_error=1;
        } else {
            s->detached=0;
            s->reading=row;
            s->data=(Preferences54){h->prefer_home,h->options[0],h->options[1],h->options[2],0,0,0};
            s->thread=CreateThread(0,0,worker55,s,0,0);
            s->status=s->thread ? USB55_BUSY : USB55_MEDIA;
        }
    }
    redraw55();
}

static void line55(CE_HANDLE dc,U i,const W *name,const W *value,int muted){
    CeRect r=shortcuts[AA_ACTION+i];
    i30_ui_fill(dc,r,home_state.pressed==(int)(AA_ACTION+i+1) ? 0x704326 : 0x311e10);
    i30_ui_text(dc,home_state.body,name,(CeRect){432,r.top,630,r.bottom},I30_UI_TEXT,0);
    i30_ui_text(dc,home_state.body,value,(CeRect){630,r.top,780,r.bottom},
                muted ? I30_UI_MUTED : 0xffd582,I30_UI_CENTER);
    if(i<3)i30_ui_fill(dc,(CeRect){432,r.bottom-1,768,r.bottom},I30_UI_RULE);
}
static int paint55(CE_HANDLE dc){
    if(home_state.settings_open==2){
        U s=settings55.status;
        line55(dc,0,L"USB에 백업",s==USB55_SAVED ? L"저장 완료" : s==USB55_WRITE ? L"파일 확인" : L"새 파일",s==USB55_BUSY);
        line55(dc,1,L"USB에서 복원",s==USB55_READ ? L"읽기 실패" : L"미리 보기",s==USB55_BUSY);
        line55(dc,2,L"시스템 정보",L"자세히",0);
        line55(dc,3,L"빠른 설정",s==USB55_BUSY ? L"처리 중" : s==USB55_MEDIA ? L"USB 확인" : L"돌아가기",1);
        return 1;
    }
    if(home_state.settings_open==4){
        Memory m;
        m.length=sizeof(m);
        GlobalMemoryStatus(&m);
        U mb=m.free>>20;
        W free_mb[]={mb>=100?'0'+mb/100:' ',mb>=10?'0'+(mb/10)%10:' ','0'+mb%10,' ','M','i','B',0};
        line55(dc,0,L"소프트웨어",L"OASIS 55",0);
        line55(dc,1,L"가용 메모리",free_mb,0);
        line55(dc,2,L"미디어 연결",home_state.radio_state ? L"연동 중" : L"대기 중",0);
        line55(dc,3,L"설정 관리",L"돌아가기",1);
        return 1;
    }
    return 0;
}
