/* Included on the GDdNavi UI thread, after the existing option readers.
 * Pages 1..4 are Quick, Manage, Review and Status respectively. */
#ifdef OASIS_HOME61
#include "panel61.h"
#endif
#ifdef OASIS_HOME56
/* No driver registration, USB enumeration or signal consumption on Home.
 * "Open" describes an action. The transport owns link and auth state. */
static void check56(void){
    HomeState *h=&home_state;
    if(!absent55(W54(I30_SAFE_MODE_PREF))) h->aa_error=2;
    else if(!absent55(L"\\DiskA\\install.a")) h->aa_error=3;
    else if((GetFileAttributesW(L"\\DiskA\\Application\\NAVI\\i30nav.dll")&16U) ||
            (GetFileAttributesW(L"\\DiskA\\Application\\NAVI\\i30usb.dll")&16U)) h->aa_error=4;
    else if(h->aa_error!=1) h->aa_error=0;
}
static const W *action56(void){
#ifdef OASIS_HOME61
    if (!home_state.aa_error) {
#ifdef OASIS_HOME62
        if(settings55.status61 && link62(home_state.map,O62_QUERY)==O62_PARKED)return L"AA로 복귀";
#endif
        if (settings55.status61==1) return L"AA 연결됨";
        if (settings55.status61==2 || settings55.status61==3) return L"AA 실행 중";
        if (settings55.status61==4) return L"AA 상태 확인";
    }
#endif
    switch(home_state.aa_error){
    case 1:return L"연결 다시 시도";
    case 2:return L"안전 모드 확인";
    case 3:return L"업데이트 확인";
    case 4:return L"AA 파일 확인";
    default:return L"Android Auto";
    }
}
#ifdef OASIS_SETTINGS63
/* AV only publishes while Home owns its panel. Preserve observed capabilities,
 * never a window handle, title, device identifier or authority to send actions. */
enum { SEEN63=1U<<22, RADIO63=1U<<23 };
#ifdef OASIS_STATION87
#include "station87.h"
#endif
static U media_snapshot63(U sample,U flags){
    U bits=flags&(HOME_AV_SOURCE_MASK|HOME_AV_STATUS_MASK|HOME_AV_CAN_OPEN|HOME_AV_CAN_SEEK|HOME_AV_MUTED);
    if(sample&0xff0000U){
#ifdef OASIS_STATION87
        bits|=pack_tuner87(sample);
#endif
        return (bits&~HOME_AV_SOURCE_MASK)|RADIO63|SEEN63;
    }
    U src=bits&HOME_AV_SOURCE_MASK;
    return !src || src>HOME_AV_CD ? SEEN63 : bits|SEEN63;
}
static const W *source63(U av){
    static const W *const sources[]={L"선택 안 됨",L"DMB",L"USB",L"iPod",L"AUX",L"Bluetooth",L"CD"};
    if(!(av&SEEN63))return L"확인 전";
    if(av&RADIO63)return L"라디오";
    U index=(av&HOME_AV_SOURCE_MASK)>>8;
    return index<sizeof(sources)/sizeof(*sources)?sources[index]:L"확인 필요";
}
static const W *access63(U av,U flag){
    return !(av&SEEN63) ? L"확인 전" : av&flag ? L"가능" : L"사용 불가";
}
static const W *playback63(U av){
    if(!(av&SEEN63))return L"확인 전";
    if(av&HOME_AV_MEDIA_ERROR)return L"장치 확인";
    if(av&HOME_AV_MEDIA_EMPTY)return L"파일 없음";
    if(av&HOME_AV_MEDIA_LOADING)return L"읽는 중";
    if(av&HOME_AV_MEDIA_WAITING)return (av&HOME_AV_SOURCE_MASK)==HOME_AV_DMB ? L"수신 대기" : L"연결 대기";
    if(av&HOME_AV_MUTED)return L"음소거";
    if(av&HOME_AV_PAUSED)return L"일시 정지";
    if(av&HOME_AV_STOPPED)return L"정지";
    if(av&HOME_AV_PLAYING)return L"재생 중";
    return av&RADIO63 ? L"선국됨" : av&HOME_AV_MEDIA_READY ? L"준비됨" : L"미확인";
}
#endif
static const W *source56(void){
    const W *const sources[]={L"선택 안 됨",L"DMB",L"USB",L"iPod",L"AUX",L"Bluetooth",L"CD"};
    U index=(home_state.radio_controls & HOME_AV_SOURCE_MASK)>>8;
    if(!home_state.radio_state || !home_state.radio_state->listener)return L"연동 대기";
    if(radio_active())return L"라디오";
    return index<sizeof(sources)/sizeof(*sources) ? sources[index] : L"확인 필요";
}
#endif
#ifdef OASIS_HOME58
#include "shortcut58.h"
#endif
static void redraw55(void){
#ifdef OASIS_SETTINGS63
    if(home_state.clock_settings){
        InvalidateRect(home_state.clock_settings,0,0);
        return;
    }
    if(!home_state.panel)return;
#endif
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
#ifdef OASIS_SETTINGS63
    if(s->detached || !home_state.clock_settings || home_state.settings_open!=2){
#else
    if(s->detached || !home_state.active || home_state.settings_open!=2){
#endif
        s->status=0;
#ifdef OASIS_SETTINGS63
        /* A reopened dialog may still be showing the previous worker as busy. */
        if(home_state.clock_settings){
            home_state.clock_pressed=0;
            redraw55();
        }
#endif
        return;
    }
#ifdef OASIS_SETTINGS63
    home_state.clock_pressed=0; /* Completion can replace the page under a held finger. */
#endif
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
#ifdef OASIS_HOME61
#ifdef OASIS_HOME62
    if(h->settings_open>=10 && h->settings_open<=13){
        unsigned page=h->settings_open;
        if(row==3)h->settings_open=page==10 ? 4 : 10;
        else if(page==10)h->settings_open=11+row;
        else if(row==2){
            int v=s->routing61;
            int ok=save_guard62() && (page==13 ? select58(0) :
                v>=0 && read_route61()==v && save61(page==11 ? v&15 : v&16));
            if(ok)h->settings_open=10;
            else h->setting_error=1;
        }
        redraw55();
        return;
    }
#endif
    if(h->settings_open==PANEL61_IMPORT) {
        if(row!=3 || s->status!=USB55_PREVIEW)return;
        if(!save61(unpack61(&s->data)))h->setting_error=1;
        else {h->settings_open=2;detach55();}
        redraw55();
        return;
    }
    if(h->settings_open==PANEL61_AUDIO) {
        h->setting_error=!choose61(row);
        redraw55();
        return;
    }
#endif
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
#ifdef OASIS_HOME56
#ifdef OASIS_HOME60
    } else if(h->settings_open==7){
        if(row!=3)return;
        h->settings_open=4;
    } else if(h->settings_open==4 && row==0){
        h->settings_open=7;
#endif
    } else if(h->settings_open==4){
        if(row!=3)return;
#ifdef OASIS_HOME61
        h->settings_open=s->system_origin;
#else
        h->settings_open=5;
#endif
        options54();
        check56();
#endif
#ifdef OASIS_HOME58
    } else if(h->settings_open==6){
        if(row==3 || select58(row)) h->settings_open=2;
        else h->setting_error=1;
    } else if(h->settings_open==2 && row==3){
        s->shortcut=read58();
        h->settings_open=6;
#endif
    } else if(h->settings_open==4 || row==3){
        h->settings_open=h->settings_open==4 ? 2 : 1;
        options54();
    } else if(row==2){
#ifdef OASIS_HOME61
        s->manager_origin=2;
#endif
#ifdef OASIS_HOME56
        h->settings_open=5;
        options54();
        check56();
#else
        h->settings_open=4;
#endif
    } else {
        options54();
        if(!row && (startup55()!=(int)h->prefer_home ||
            h->options[0]<0 || h->options[1]<0 || h->options[2]<0)){
            h->setting_error=1;
        } else {
            s->detached=0;
            s->reading=row;
            s->data=(Preferences54){h->prefer_home,h->options[0],h->options[1],h->options[2],0,0,0,
#ifdef OASIS_SETTINGS63
                0,
#endif
            };
#ifdef OASIS_HOME61
            if(!row) {
                int route=read_route61();
                if(route<0){h->setting_error=1;redraw55();return;}
                pack61(&s->data,(U)route);
#ifdef OASIS_SETTINGS63
                int footer=read58();
                if(footer<0 || footer!=s->shortcut || !save_guard62()){
                    h->setting_error=1;redraw55();return;
                }
                s->data.footer=(uint8_t)(footer+1);
#endif
            }
#endif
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
#ifdef OASIS_HOME62
    if(home_state.settings_open>=10 && home_state.settings_open<=13){
        const W *names[]={L"운전석 통화",L"후진 음악 설정",L"홈 바로가기"};
        int v=settings55.routing61;
        if(home_state.settings_open==10){
            line55(dc,0,names[0],v<0 ? L"확인 필요" : v&16 ? L"선호" : L"기본",0);
            line55(dc,1,names[1],v<0 ? L"확인 필요" : v&15 ? L"사용자 설정" : L"기본",0);
            line55(dc,2,names[2],shortcut58(settings55.shortcut),0);
            line55(dc,3,L"시스템 정보",L"돌아가기",1);
        }else{
            unsigned i=home_state.settings_open-11;
            line55(dc,0,names[i],L"초기화",1);
            line55(dc,1,L"변경 후",i==0 ? L"기본" : i==1 ? L"음량 유지" : L"연결 관리",1);
            line55(dc,2,L"이 항목만",L"초기화",0);
            line55(dc,3,L"변경 없이",L"취소",0);
        }
        return 1;
    }
#endif
#ifdef OASIS_HOME61
    if(home_state.settings_open==PANEL61_AUDIO || home_state.settings_open==PANEL61_IMPORT){
        int review=home_state.settings_open==PANEL61_IMPORT;
        const int v=review ? unpack61(&settings55.data) : settings55.routing61;
        const W *levels[]={L"20%",L"40%",L"60%",L"80%"};
        const W *bad=L"확인 필요";
        line55(dc,0,L"후진 시 음악",v<0 ? bad : (v&3)==1 ? L"감쇠" : (v&3)==2 ? L"음소거" : L"유지",v<0);
        line55(dc,1,L"줄일 음량",v<0 ? bad : (v&3)==1 ? levels[(v>>2)&3] : L"감쇠 선택 시",v<0 || (v&3)!=1);
        line55(dc,2,L"운전석 통화",v<0 ? bad : v&16 ? L"선호" : L"기본",v<0);
        if(review)line55(dc,3,L"소리 설정만",L"저장",0);
        else line55(dc,3,L"후석 취침",settings55.sleep_preview ? L"이번만" : L"해제",v<0);
        return 1;
    }
#endif
#ifdef OASIS_HOME58
    if(home_state.settings_open==6){
        for(int i=0;i<3;i++)
            line55(dc,i,shortcut58(i),settings55.shortcut==i ? L"사용 중" : L"선택",settings55.shortcut!=i);
        line55(dc,3,L"변경 없이",L"돌아가기",1);
        return 1;
    }
#endif
    if(home_state.settings_open==2){
        U s=settings55.status;
#ifdef OASIS_HOME58
        if(s==USB55_MEDIA) line55(dc,0,L"USB에 백업",L"USB 확인",1);
        else
#endif
        line55(dc,0,L"USB에 백업",s==USB55_SAVED ? L"저장 완료" : s==USB55_WRITE ? L"파일 확인" : L"새 파일",s==USB55_BUSY);
        line55(dc,1,L"USB에서 복원",s==USB55_READ ? L"읽기 실패" : L"미리 보기",s==USB55_BUSY);
#ifdef OASIS_HOME56
        line55(dc,2,L"연결 관리",L"자세히",0);
#else
        line55(dc,2,L"시스템 정보",L"자세히",0);
#endif
#ifdef OASIS_HOME58
        line55(dc,3,L"홈 바로가기",s==USB55_BUSY ? L"처리 중" : settings55.shortcut<0 ?
               L"확인 필요" : shortcut58(settings55.shortcut),s==USB55_BUSY);
#else
        line55(dc,3,L"빠른 설정",s==USB55_BUSY ? L"처리 중" : s==USB55_MEDIA ? L"USB 확인" : L"돌아가기",1);
#endif
        return 1;
    }
#ifdef OASIS_HOME56
    if(home_state.settings_open==5){
        const int usb=home_state.options[2];
#ifdef OASIS_HOME61
#ifdef OASIS_SETTINGS63
        line55(dc,0,L"Android Auto",home_state.aa_error ? action56() :
               settings55.status61==4 ? L"상태 확인" : settings55.status61 ? L"연결됨" : L"대기",1);
#else
        line55(dc,0,action56(),home_state.aa_error>1 ? L"다시 확인" : settings55.status61 ? L"상태 보기" : L"열기",0);
#endif
#else
        line55(dc,0,action56(),home_state.aa_error>1 ? L"다시 확인" : L"열기",0);
#endif
#ifdef OASIS_SETTINGS63
        line55(dc,1,L"AA 출력 선호",usb<0 ? L"확인 필요" : usb ? L"USB" : L"Bluetooth",1);
#else
        line55(dc,1,L"AA 소리 설정",usb<0 ? L"확인 필요" : usb ? L"USB" : L"Bluetooth",0);
#endif
#ifdef OASIS_HOME59
        const U av=home_state.radio_controls;
        const int open=home_state.radio_state && home_state.radio_state->listener && (av & HOME_AV_CAN_OPEN);
        const W *hint=!(av & HOME_AV_SOURCE_MASK) && !radio_active() ? L"현재 미디어" :
            av & HOME_AV_MEDIA_ERROR ? L"장치 확인" :
            av & HOME_AV_MEDIA_EMPTY ? L"파일 없음" :
            av & HOME_AV_MEDIA_LOADING ? L"읽는 중" :
            av & HOME_AV_MEDIA_WAITING ? ((av & HOME_AV_SOURCE_MASK)==HOME_AV_DMB ? L"수신 대기" : L"연결 대기") :
            av & HOME_AV_MUTED ? L"음소거" :
            av & HOME_AV_PAUSED ? L"일시 정지" :
            av & HOME_AV_PLAYING ? L"재생 중" : open ? L"화면 열기" : L"상태 확인";
        line55(dc,2,source56(),hint,!open);
#else
        line55(dc,2,L"현재 미디어",source56(),!(home_state.radio_controls & HOME_AV_CAN_OPEN));
#endif
        line55(dc,3,L"시스템 정보",L"자세히",0);
        return 1;
    }
#endif
#ifdef OASIS_HOME60
    if(home_state.settings_open==7){
        // Display-only build data. Never touch the OEM version record.
        i30_ui_text(dc,home_state.heading,L"OASIS",(CeRect){432,82,620,129},I30_UI_TEXT,0);
        i30_ui_text(dc,home_state.body,
#ifdef OASIS_HOME61
#ifdef OASIS_SETTINGS63
                    L"62.2  개선형"
#else
                    L"61.1  개선형"
#endif
#else
                    L"60.1  개선형"
#endif
                    ,(CeRect){615,82,772,129},0xffd582,I30_UI_CENTER);
        i30_ui_text(dc,home_state.body,L"Open Auto System",
                    (CeRect){432,123,768,149},I30_UI_MUTED,0);
        i30_ui_text(dc,home_state.body,L"Integration Suite",
                    (CeRect){432,149,768,175},I30_UI_MUTED,0);
        i30_ui_fill(dc,(CeRect){432,180,768,181},I30_UI_RULE);
        i30_ui_text(dc,home_state.body,L"기반 소프트웨어",(CeRect){432,181,773,219},I30_UI_MUTED,0);
        i30_ui_text(dc,home_state.body,L"GD13MY.KOR.SOP.00.061",(CeRect){432,220,773,258},I30_UI_TEXT,0);
        line55(dc,3,L"시스템 정보",L"돌아가기",0);
        return 1;
    }
#endif
    if(home_state.settings_open==4){
        Memory m;
        m.length=sizeof(m);
        GlobalMemoryStatus(&m);
        U mb=m.free>>20;
        W free_mb[]={mb>=100?'0'+mb/100:' ',mb>=10?'0'+(mb/10)%10:' ','0'+mb%10,' ','M','i','B',0};
#ifdef OASIS_HOME56
#ifdef OASIS_HOME58
#ifdef OASIS_HOME59
#ifdef OASIS_HOME60
#ifdef OASIS_HOME61
#ifdef OASIS_SETTINGS63
        line55(dc,0,L"소프트웨어 정보",L"자세히",0);
#else
        line55(dc,0,L"OASIS  61.1",L"제품 정보",0);
#endif
#else
        line55(dc,0,L"OASIS  60.1",L"제품 정보",0);
#endif
#else
        line55(dc,0,L"소프트웨어",L"OASIS 59",0);
#endif
#else
        line55(dc,0,L"소프트웨어",L"OASIS 58",0);
#endif
#else
        line55(dc,0,L"소프트웨어",L"OASIS 56",0);
#endif
        line55(dc,1,L"가용 메모리",free_mb,0);
#ifdef OASIS_HOME60
#ifdef OASIS_HOME61
        U mode=settings55.status61;
        line55(dc,2,L"영상 가속",mode==3 ? L"DSP" : mode==2 ? L"SW" :
                mode==1 ? L"영상 대기" : mode ? L"확인 필요" : L"AA 대기",mode!=2 && mode!=3);
#else
        /* A stored preference cannot tell us which backend owns a frame. */
        line55(dc,2,L"영상 가속",FindWindowW(projection_class,0) ? L"확인 중" : L"AA 대기",1);
#endif
#else
        line55(dc,2,L"현재 미디어",source56(),0);
#endif
#ifdef OASIS_HOME61
        line55(dc,3,settings55.system_origin==5 ? L"연결 관리" : L"홈 화면",L"돌아가기",1);
#else
        line55(dc,3,L"연결 관리",L"돌아가기",1);
#endif
#else
        line55(dc,0,L"소프트웨어",L"OASIS 55",0);
        line55(dc,1,L"가용 메모리",free_mb,0);
        line55(dc,2,L"미디어 연결",home_state.radio_state ? L"연동 중" : L"대기 중",0);
        line55(dc,3,L"설정 관리",L"돌아가기",1);
#endif
        return 1;
    }
    return 0;
}
