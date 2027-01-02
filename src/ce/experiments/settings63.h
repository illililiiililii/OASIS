/* Single entry from the stock Other row. Page numbers shared with manage55.
 * No Home window or Home font is required. The UI thread alone changes pages. */
enum { START63=1, USB63=2, REVIEW63=3, HOME63=6, RESET63=10, FIRST_TAB63=7, LINK63=14, INFO63=15, MEDIA63=16 };
#ifdef OASIS_STATUS92
enum { STATUS92=18 };
static U available92(void){
    Memory m;
    m.ram=0;
    m.free=UINT32_MAX;
    m.length=sizeof(m);
    GlobalMemoryStatus(&m);
    return m.ram && m.free<=m.ram ? m.free>>20 : UINT16_MAX;
}
static const W *amount92(W *text,U mb){
    if(mb>4095)return L"미확인";
    W *p=text;
    if(mb>=1000)*p++='0'+mb/1000;
    if(mb>=100)*p++='0'+(mb/100)%10;
    if(mb>=10)*p++='0'+(mb/10)%10;
    *p++='0'+mb%10;
    *p++=' '; *p++='M'; *p++='i'; *p++='B'; *p=0;
    return text;
}
static int monitor92(unsigned page){return page==MEDIA63 || page==STATUS92;}
#else
#define monitor92(page) ((page)==MEDIA63)
#endif
#ifdef OASIS_LAB94
#include "lab94.h"
static const uint8_t tabs63[]={START63,PANEL61_AUDIO,HOME63,USB63,LAB94};
static const W *const tab_names63[]={L"시작 및 연결",L"소리",L"홈 및 버튼",L"백업 및 복원",L"실험 기능"};
enum { TABS63=5, STEP63=152, FACE63=144 };
#else
enum { TABS63=4, STEP63=190, FACE63=182 };
static const uint8_t tabs63[]={START63,PANEL61_AUDIO,HOME63,USB63};
static const W *const tab_names63[]={L"시작 및 연결",L"소리",L"홈 및 버튼",L"백업 및 복원"};
#endif
static const W *const reset_names63[]={L"프라이버시 통화",L"후진 음악",L"홈 하단 바로가기"};
static const W *const startup_names63[]={L"시작 화면",L"USB 연결 시 Android Auto",
                                       L"시동 시 Android Auto",L"Android Auto 소리 출력"};
static const W *option63(int i,int value){
    if(value<0)return L"확인 필요";
    if(i==0)return value ? L"홈" : L"지도";
    if(i==3)return value ? L"USB" : L"Bluetooth";
    return value ? L"자동" : L"수동";
}
#ifdef OASIS_CONTROLS111
#include "controls111.h"
#endif
#ifdef OASIS_CHIME66
#include "tones66.h"
#endif
#ifdef OASIS_MEDIA77
#ifdef OASIS_FIXTURE78
#include "route_fixture78.h"
#endif
#ifdef OASIS_ROUTE96_VIEW
#if !defined(OASIS_ROUTE78) || !defined(OASIS_STATUS92) || !defined(OASIS_SNAPSHOT80)
#error Route display requires checked session snapshots
#endif
#include "../ce_aa_route96.h"
#endif
static const W *snapshot77(int state){
#ifdef OASIS_ROUTE96_VIEW
    settings55.path96=0;
#endif
#ifdef OASIS_SNAPSHOT80
    if(!state)return observe61()==0 ? L"AA 대기" : L"미확인";
#else
    if(!state)return L"AA 대기";
#endif
    if(state==4 || event61(L"OASIS.77.Monitor")!=1)return L"미확인";
#ifdef OASIS_ROUTE96_VIEW
    unsigned path=read_path96();
#endif
    int held=event61(L"OASIS.77.Wave");
    if(held<0 || event61(L"OASIS.77.Monitor")!=1 || observe61()!=state)return L"미확인";
#ifdef OASIS_ROUTE78
    if(event61(L"OASIS.77.Wave")!=held)return L"미확인";
#ifdef OASIS_ROUTE96_VIEW
    if(read_path96()!=path) return L"미확인";
#endif
#ifdef OASIS_SNAPSHOT80
    /* A closed publisher can turn its last event into an orphan. */
    if(event61(L"OASIS.77.Monitor")!=1 || observe61()!=state)return L"미확인";
#endif
#ifdef OASIS_ROUTE96_VIEW
    settings55.path96=(uint8_t)path;
#endif
    return held ? L"AA 점유 중" : L"AA 미점유";
#else
    return held ? L"사용 중" : L"사용 안 함";
#endif
}
#endif
#ifdef OASIS_REFRESH80
/* Called from the existing settings event loop after the OEM ownership check.
 * No new timer, page re-entry, disk access or playback command. */
static int refresh80(U now){
    unsigned page=home_state.settings_open;
    Settings55 *s=&settings55;
    if((!monitor92(page) && page!=INFO63) || s->thread || home_state.clock_pressed ||
#ifdef OASIS_LAB94
       now-s->update61<interval94(page,s->lab94))return 0;
#else
       now-s->update61<1000U)return 0;
#endif
    s->update61=now;
    U mode=observe61();
#ifdef OASIS_ROUTE96_VIEW
    unsigned prior=s->path96;
#endif
    const W *lease=monitor92(page) ? snapshot77(mode) : s->lease77;
#ifdef OASIS_STATUS92
    U mb=page==STATUS92 ? available92() : s->free92;
    if(s->free92==mb && s->status61==mode && s->lease77==lease
#ifdef OASIS_ROUTE96_VIEW
       && prior==s->path96
#endif
       )return 0;
    s->free92=mb;
#else
    if(s->status61==mode && s->lease77==lease)return 0;
#endif
    s->status61=mode;
    s->lease77=lease;
    return 1;
}
#endif
static void page63(unsigned page){
#ifdef OASIS_LAB94
    settings55.from94=home_state.settings_open==LAB94 && (page==TONES66 || page==MEDIA63);
    if(page==LAB94 || page==MEDIA63)settings55.lab94=read94();
#endif
#ifdef OASIS_CHIME66
    cancel66();
    if(page==TONES66){
        int t=read66(0);
        settings55.invalid66=t<0;
        settings55.tones=t<0?0:t;
    }
#endif
    HomeState *h=&home_state;
    if(page!=PANEL61_IMPORT && page!=REVIEW63)detach55();
    h->clock_pressed=0;
    h->settings_open=page;
    h->setting_error=h->clock_save_failed=0;
    h->prefer_home=selected_startup();
    options54();
    if(page==LINK63 || page==INFO63 || monitor92(page)){
        settings55.status61=observe61();
#ifdef OASIS_MEDIA77
#ifdef OASIS_STATUS92
        if(page==STATUS92)settings55.free92=available92();
#endif
        if(monitor92(page))settings55.lease77=snapshot77(settings55.status61);
#endif
        check56();
    }
    settings55.routing61=read_route61();
    settings55.shortcut=read58();
}
static int row63(unsigned page,int i){
    Settings55 *s=&settings55;
    if(s->thread || i<0 || i>=5)return 0;
    switch(page){
#ifdef OASIS_LAB94
#ifdef OASIS_ARCHIVE94
    case LAB94:return i>=3 || (i!=1 && s->lab94>=0);
#else
    case LAB94:return i==3 || ((i==0 || i==2) && s->lab94>=0);
#endif
#endif
    case START63:return i<5;
    case LINK63:return i==1 || i==3 || i==4;
#ifdef OASIS_MEDIA77
#ifdef OASIS_LINKS85
    case MEDIA63:return i==3 || i==4;
#else
    case MEDIA63:return i==4;
#endif
#else
    case MEDIA63:return 0;
#endif
#ifdef OASIS_STATUS92
    case STATUS92:return 0;
    case INFO63:return i==1 || i==4;
#elif defined(OASIS_CHIME66)
    case INFO63:return i==1;
#else
    case INFO63:return 0;
#endif
    case HOME63:return i==0 || (i==1 && s->shortcut>=0);
    case PANEL61_AUDIO:return i<4 && s->routing61>=0 && (i!=1 || (s->routing61&3)==1);
    case USB63:return i<3;
    case RESET63:return i<2 || (i==2 && s->shortcut>=0);
#ifdef OASIS_REVIEW76
    case REVIEW63:{
        if(s->status!=USB55_PREVIEW)return 0;
        if(i==4)return unpack61(&s->data)>=0;
        int current=i ? home_state.options[i-1] : (int)home_state.prefer_home;
        return current>=0 && value55(i)!=current;
    }
    case PANEL61_IMPORT:
        if(s->status!=USB55_PREVIEW)return 0;
        if(i==3)return s->routing61>=0 && unpack61(&s->data)>=0 && unpack61(&s->data)!=s->routing61;
        return i==4 && s->data.footer && s->shortcut>=0 && s->data.footer!=s->shortcut+1;
#else
    case REVIEW63:return s->status==USB55_PREVIEW && (i<4 || unpack61(&s->data)>=0);
    case PANEL61_IMPORT:return s->status==USB55_PREVIEW &&
        ((i==3 && s->routing61>=0) || (i==4 && s->data.footer && s->shortcut>=0));
#endif
    default:return page>=11 && page<=13 && (i==2 || i==3);
    }
}
static int hit55(int32_t xy){
    int x=(int16_t)xy,y=(int16_t)((uint32_t)xy>>16);
    if(x<24 || x>=776 || y<0 || y>=480)return 0;
    if(y<72)return x>=636 ? 6 : 0;
    if(y>=78 && y<136 && (x-24)%STEP63<FACE63){
#ifdef OASIS_LAB94
        if((x-24)/STEP63==4)return TAB94;
#endif
        return FIRST_TAB63+(x-24)/STEP63;
    }
#ifdef OASIS_CHIME66
    if(home_state.settings_open==TONES66){
        if(y<142 || y>=412 || (y-142)%54>=52)return 0;
        int i=(y-142)/54;
        if(i==1 || i==2)return x>=604 ? 10+i : x<594 ? i+1 : 0;
        return x<594 ? i+1 : 0;
    }
#endif
    int row=(y-148)/64;
    return y>=148 && (y-148)%64<60 && row63(home_state.settings_open,row) ? row+1 : 0;
}
static void line63(H dc,int i,const W *label,const W *value){
    HomeState *h=&home_state;
    int top=148+i*64;
    int active=row63(h->settings_open,i);
    const CeRect rect={24,top,776,top+60};
    if(active && h->clock_pressed==i+1)i30_ui_fill(dc,rect,I30_UI_HEADER);
    i30_ui_text(dc,h->clock_body,label,(CeRect){44,top,529,top+60},I30_UI_TEXT,0);
#ifdef OASIS_CONTROLS111
    /* Keep the hidden version gesture visually indistinguishable from information. */
    if(active && !(h->settings_open==INFO63 && i==1))
        control111(dc,(CeRect){
#ifdef OASIS_RETIRE112
                   h->settings_open==MEDIA63 && i==3 ? 520 :
#endif
                   530,top+5,764,top+55},value,
                   kind111(h->settings_open,i),h->clock_pressed==i+1);
    else
#endif
    i30_ui_text(dc,h->clock_body,value,(CeRect){529,top,764,top+60},
                active ? 0xffd582 : I30_UI_MUTED,I30_UI_CENTER);
    i30_ui_fill(dc,(CeRect){44,top+60,756,top+61},I30_UI_RULE);
}
static void paint63(H dc){
    HomeState *h=&home_state;
    Settings55 *s=&settings55;
    int page=h->settings_open, v=s->routing61;
    int tab=page==LINK63 || page==INFO63 || monitor92(page) ? START63 : page==REVIEW63 || page==PANEL61_IMPORT || page>=RESET63 ? USB63 : page;
#ifdef OASIS_CHIME66
    if(page==TONES66)tab=PANEL61_AUDIO;
#endif
#ifdef OASIS_LAB94
    if(page==LAB94 || (s->from94 && (page==TONES66 || page==MEDIA63)))tab=LAB94;
#endif
    int sub=page!=tab;
    int err=h->setting_error || h->clock_save_failed;
    const W *hint=err ? L"저장 확인 필요" : s->thread ? L"USB 처리 중" :
        page==PANEL61_AUDIO ? L"선호 저장만 가능" :
        page==REVIEW63 ? L"누른 항목만 복원" : page==PANEL61_IMPORT ? L"복원 미리보기" :
#ifdef OASIS_MEDIA77
#ifdef OASIS_REFRESH80
#ifdef OASIS_MEDIA81
        page==MEDIA63 ? (s->status61==3 ? L"미디어  ·  AA 영상 DSP" :
                        s->status61==2 ? L"미디어  ·  AA 영상 SW" :
                        s->status61==1 ? L"미디어  ·  영상 대기" :
                        s->status61 ? L"미디어  ·  AA 확인 필요" : L"미디어  ·  AA 대기") :
#else
        page==MEDIA63 ? L"홈 기록  ·  AA 상태" :
#endif
#else
        page==MEDIA63 ? L"미디어  ·  하단 눌러 갱신" :
#endif
#else
        page==MEDIA63 ? L"미디어 접근" :
#endif
#ifdef OASIS_STATUS92
        page==STATUS92 ? L"시스템 상태" :
#endif
        page==LINK63 ? L"연결 관리" : page==INFO63 ? L"소프트웨어 정보" :
#ifdef OASIS_LAB94
        page==LAB94 ? L"재시작 필요 없음" :
#endif
        page>=RESET63 ? L"선택 초기화" :
        page==USB63 && s->status==USB55_MEDIA ? L"USB 확인" : L"";
#ifdef OASIS_CHIME66
    if(page==TONES66)hint=err ? L"변경 또는 재생 불가" : L"시동음 미리 보기";
#endif
    i30_ui_fill(dc,(CeRect){0,0,800,480},I30_UI_BACKGROUND);
    i30_ui_fill(dc,(CeRect){0,0,800,72},I30_UI_HEADER);
    i30_ui_text(dc,h->clock_body,L"편의 기능",(CeRect){28,0,278,72},I30_UI_TEXT,0);
    i30_ui_text(dc,h->clock_body,hint,(CeRect){288,0,620,72},err?I30_UI_WARNING:I30_UI_MUTED,I30_UI_CENTER);
    const CeRect exit={644,9,776,63};
    paint_action_surface(dc,exit,h->clock_pressed==6,0);
    i30_ui_text(dc,h->clock_body,sub ? L"뒤로" : L"완료",exit,I30_UI_TEXT,I30_UI_CENTER);
    for(int i=0;i<TABS63;i++){
        int left=24+STEP63*i;
        CeRect r={left,78,left+FACE63,136};
        int action=FIRST_TAB63+i;
#ifdef OASIS_LAB94
        if(i==4)action=TAB94;
#endif
        int selected=tab==tabs63[i];
        paint_action_surface(dc,r,h->clock_pressed==action,selected);
        i30_ui_text(dc,h->clock_body,tab_names63[i],r,I30_UI_TEXT,I30_UI_CENTER);
        if(selected)i30_ui_fill(dc,(CeRect){left+FACE63/2-29,132,left+FACE63/2+29,135},0xffd582);
    }
#ifdef OASIS_CHIME66
    if(page==TONES66){panel66(dc);return;}
#endif
    if(s->thread){
        line63(dc,0,s->reading ? L"백업 읽는 중" : L"백업 저장 중",L"USB 연결 유지");
        return;
    }
#ifdef OASIS_LAB94
    if(page==LAB94){
        int p=s->lab94;
        line63(dc,0,L"AA 영상 복호 선호",p<0 ? L"확인 필요" : (p&3)==AUTO94 ? L"자동" :
               (p&3)==ARM94 ? L"소프트웨어" : L"DSP 가속");
        line63(dc,1,L"DSP 미지원  ·  적용 방식",L"ARM 소프트웨어");
        line63(dc,2,L"음향 경로 빠른 갱신",p<0 ? L"확인 필요" : p&FAST94 ? L"0.25초" : L"1초");
        line63(dc,3,L"현재 미디어 및 음향 경로",L"열기");
#ifdef OASIS_ARCHIVE94
        line63(dc,4,L"웰컴 · 굿바이 소리",L"미리 듣기");
#endif
        return;
    }
#endif
    if(page==START63 || page==REVIEW63){
        for(int i=0;i<4;i++){
            int current=i ? h->options[i-1] : (int)h->prefer_home;
            int val=page==REVIEW63 ? value55(i) : current;
            line63(dc,i,startup_names63[i],page==REVIEW63 && val==current ? L"동일" : option63(i,val));
        }
        if(page==START63)line63(dc,4,L"연결 관리",L"열기");
        if(page==REVIEW63 && unpack61(&s->data)>=0)line63(dc,4,s->data.footer ? L"소리 및 홈 바로가기" : L"소리 설정",L"미리 보기");
    }else if(page==LINK63 || page==INFO63 || monitor92(page)){
        U mode=s->status61;
        const W *video=mode==3 ? L"DSP" : mode==2 ? L"SW" :
                mode==1 ? L"영상 대기" : mode ? L"확인 필요" : L"AA 대기";
        if(page==MEDIA63){
            U av=h->last_media63;
#ifdef OASIS_ROUTE84
            /* This row is a Home snapshot, never an AV transport command. */
#ifdef OASIS_STATION87
            W tuner[STATION87_CAPACITY];
            const W *name=station87(av,tuner) ? tuner : source63(av);
            line63(dc,0,L"최근 홈 미디어",playback63(av));
            i30_ui_text(dc,h->clock_body,name,(CeRect){284,148,526,208},I30_UI_TEXT,I30_UI_CENTER);
#else
            line63(dc,0,L"마지막 홈 미디어",playback63(av));
            i30_ui_text(dc,h->clock_body,source63(av),(CeRect){304,148,520,208},I30_UI_TEXT,I30_UI_CENTER);
#endif
            line63(dc,1,L"홈에서 화면 열기",access63(av,HOME_AV_CAN_OPEN));
            line63(dc,2,L"곡 또는 채널 이동",access63(av,HOME_AV_CAN_SEEK));
#ifdef OASIS_LINKS85
#ifdef OASIS_NEXT99
            line63(dc,3,L"AA 음악 출력 설정 열기",
                   preference99(mode && mode!=4 && s->lease77 ? s->path96 : 0,h->options[2]));
#else
            line63(dc,3,L"AA 음악 출력 설정 열기",option63(3,h->options[2]));
#endif
#else
            line63(dc,3,L"Android Auto 음악 출력 설정",option63(3,h->options[2]));
#endif
#else
            line63(dc,0,L"마지막 홈 미디어",source63(av));
            line63(dc,1,L"재생 상태",playback63(av));
            line63(dc,2,L"홈에서 화면 열기",access63(av,HOME_AV_CAN_OPEN));
            line63(dc,3,L"곡 또는 채널 이동",access63(av,HOME_AV_CAN_SEEK));
#endif
#ifdef OASIS_MEDIA77
#ifdef OASIS_ROUTE84
#ifdef OASIS_STATION87
#ifdef OASIS_ROUTE96_VIEW
            const W *setting=mode ? music_label96(s->path96) : L"현재 음향 경로";
#else
            const W *setting=L"현재 AA 오디오 장치";
#endif
#else
            const W *setting=L"AA 음향 장치 상태";
#endif
#elif defined(OASIS_MEDIA81)
            const W *setting=h->options[2]<0 ? L"음악 설정 미확인  ·  AA 음향 장치" :
                    h->options[2] ? L"음악 설정   USB  ·  AA 음향 장치" : L"음악 설정   Bluetooth  ·  AA 음향 장치";
#else
            const W *setting=h->options[2]<0 ? L"AA 출력 설정 미확인  ·  장치" :
                    h->options[2] ? L"AA 출력 설정   USB  ·  장치" : L"AA 출력 설정   Bluetooth  ·  장치";
#endif
#ifdef OASIS_REFRESH80
            /* Keep the entire row touchable. Only the device status is live. */
            i30_ui_fill(dc,(CeRect){24,404,776,464},h->clock_pressed==5 ? I30_UI_HEADER : I30_UI_BACKGROUND);
            i30_ui_text(dc,h->clock_body,setting,(CeRect){44,404,520,464},I30_UI_TEXT,0);
            i30_ui_text(dc,h->clock_body,s->lease77 ? s->lease77 : L"미확인",(CeRect){520,404,677,464},I30_UI_TEXT,I30_UI_CENTER);
#ifdef OASIS_CONTROLS111
            control111(dc,(CeRect){677,409,764,459},L"갱신",BUTTON111,h->clock_pressed==5);
#else
            i30_ui_text(dc,h->clock_body,L"갱신",(CeRect){677,404,766,464},0xffd582,I30_UI_CENTER);
#endif
            i30_ui_fill(dc,(CeRect){44,464,756,465},I30_UI_RULE);
#else
            line63(dc,4,setting,s->lease77 ? s->lease77 : L"미확인");
#endif
#else
            line63(dc,4,L"Android Auto 소리 선호",option63(3,h->options[2]));
#endif
        }else if(page==LINK63){
            line63(dc,0,L"Android Auto",h->aa_error ? action56() :
                   mode==4 ? L"상태 확인" : mode ? L"연결됨" : L"대기");
#ifdef OASIS_ROUTE96_VIEW
            line63(dc,1,L"음향 경로 및 미디어",L"자세히");
#else
            line63(dc,1,L"미디어 접근 및 소리 선호",L"자세히");
#endif
            line63(dc,2,L"영상 가속",video);
            line63(dc,3,L"연결 상태",L"다시 확인");
            line63(dc,4,L"소프트웨어 정보",L"열기");
#ifdef OASIS_STATUS92
        }else if(page==STATUS92){
            W amount[9];
            line63(dc,0,L"Android Auto 서비스",mode==4 ? L"상태 확인" : mode ? L"실행 중" : L"대기");
            line63(dc,1,L"영상 가속",video);
            line63(dc,2,L"현재 AA 오디오 장치",s->lease77 ? s->lease77 : L"미확인");
            line63(dc,3,L"가용 메모리",amount92(amount,s->free92));
            line63(dc,4,L"화면 진입 시 실행 점검",h->aa_error ? action56() : L"이상 없음");
#endif
        }else{
#ifndef OASIS_STATUS92
            Memory m;
            m.length=sizeof(m);
            GlobalMemoryStatus(&m);
            U mb=m.free>>20;
            W free_mb[]={mb>=100?'0'+mb/100:' ',mb>=10?'0'+(mb/10)%10:' ','0'+mb%10,' ','M','i','B',0};
#endif
            line63(dc,0,L"Open Auto System Integration Suite",L"OASIS");
#ifdef OASIS_MEDIA77
#ifdef OASIS_STATUS92
            line63(dc,1,L"OASIS 개발 버전",L"90  개선형");
#elif defined(OASIS_SNAPSHOT80)
            line63(dc,1,L"OASIS 개발 버전",L"80  개선형");
#elif defined(OASIS_ROUTE78)
            line63(dc,1,L"OASIS 개발 버전",L"78  개선형");
#else
            line63(dc,1,L"OASIS 개발 버전",L"77  개선형");
#endif
#elif defined(OASIS_CHIME66)
            line63(dc,1,L"OASIS 개발 버전",L"66  개선형");
#else
            line63(dc,1,L"개발 버전",L"63  개선형");
#endif
            line63(dc,2,L"기반 소프트웨어   GD13MY.KOR.SOP.00.061",L"");
            line63(dc,3,L"영상 가속",video);
#ifdef OASIS_STATUS92
            line63(dc,4,L"시스템 상태",L"열기");
#else
            line63(dc,4,L"가용 메모리",free_mb);
#endif
        }
    }else if(page==PANEL61_AUDIO || page==PANEL61_IMPORT){
        static const W *const levels[]={L"20%",L"40%",L"60%",L"80%"};
        if(page==PANEL61_IMPORT)v=unpack61(&s->data);
        line63(dc,0,L"후진 시 음악",v<0 ? L"확인 필요" : (v&3)==1 ? L"감쇠" : (v&3)==2 ? L"음소거" : L"유지");
        line63(dc,1,L"줄일 음량",v>=0 && (v&3)==1 ? levels[(v>>2)&3] : L"감쇠 선택 시");
        line63(dc,2,L"프라이버시 통화",v<0 ? L"확인 필요" : v&16 ? L"운전석 선호" : L"기본");
        if(page==PANEL61_IMPORT){
#ifdef OASIS_REVIEW76
            line63(dc,3,L"소리 설정만 복원",s->routing61<0 || v<0 ? L"확인 필요" :
                   s->routing61==v ? L"동일" : L"적용");
#else
            line63(dc,3,L"소리 설정만 복원",L"적용");
#endif
            if(s->data.footer)line63(dc,4,L"홈 하단만 복원",
                s->shortcut==s->data.footer-1 ? L"동일" : shortcut58(s->data.footer-1));
        }
        else line63(dc,3,L"후석 취침",s->sleep_preview ? L"이번만" : L"해제");
    }else if(page==HOME63){
        line63(dc,0,L"시계 버튼 기능",h->clock_home ? L"홈 화면" : L"시계");
        line63(dc,1,reset_names63[2],s->shortcut<0 ? L"확인 필요" : shortcut58(s->shortcut));
    }else if(page==USB63){
#ifdef OASIS_BACKUP75
        if(s->status==USB75_SAME)line63(dc,0,L"USB에 백업",L"이미 저장됨");
        else if(s->status==USB75_EXISTS)line63(dc,0,L"기존 파일 유지",L"다른 USB 사용");
        else
#endif
        line63(dc,0,L"USB에 백업",s->status==USB55_SAVED ? L"저장 완료" : s->status==USB55_WRITE ? L"파일 확인" : L"새 파일");
        line63(dc,1,L"USB에서 복원",s->status==USB55_READ ? L"읽기 실패" : L"미리 보기");
        line63(dc,2,L"개인 설정 초기화",L"항목 선택");
    }else if(page==RESET63){
        line63(dc,0,reset_names63[0],v<0 ? L"확인 필요" : v&16 ? L"운전석 선호" : L"기본");
        line63(dc,1,reset_names63[1],v<0 ? L"확인 필요" : v&15 ? L"사용자 설정" : L"기본");
        line63(dc,2,reset_names63[2],s->shortcut<0 ? L"확인 필요" : shortcut58(s->shortcut));
    }else if(page>=11 && page<=13){
        line63(dc,0,reset_names63[page-11],L"초기화");
        line63(dc,1,L"변경 후",page==13 ? shortcut58(0) : page==11 ? L"기본" : L"음량 유지");
        line63(dc,2,L"이 항목만 초기화",L"확인");
        line63(dc,3,L"변경 없이 돌아가기",L"취소");
    }
}
static void select63(int action){
    HomeState *h=&home_state;
    Settings55 *s=&settings55;
    unsigned page=h->settings_open;
#ifdef OASIS_LAB94
    if(action==TAB94){if(!s->thread)page63(LAB94);return;}
    if(action==6 && s->from94 && (page==TONES66 || page==MEDIA63)){
        page63(LAB94);
        return;
    }
#endif
#ifdef OASIS_CHIME66
    if(page==INFO63 && action==2){
        if(tap66(&s->tap_tick,&s->taps,GetTickCount(),1))page63(TONES66);
        return;
    }
    if(page==TONES66){
        if(action==6){page63(INFO63);return;}
        if(action<6 || action>=11){h->setting_error=!change66(action);return;}
    }
#endif
    if(action==6){
        if(page==LINK63)page63(START63);
#ifdef OASIS_STATUS92
        else if(page==STATUS92)page63(INFO63);
#endif
        else if(page==INFO63 || page==MEDIA63)page63(LINK63);
        else if(page==PANEL61_IMPORT)page63(REVIEW63);
        else if(page==REVIEW63 || page==RESET63)page63(USB63);
        else if(page>=11 && page<=13)page63(RESET63);
        else DestroyWindow(h->clock_settings);
        return;
    }
    if(s->thread)return;
    if(action>=FIRST_TAB63 && action<FIRST_TAB63+4){
        page63(tabs63[action-FIRST_TAB63]);
        return;
    }
    int row=action-1;
    if(!row63(page,row))return;
#ifdef OASIS_LAB94
    if(page==LAB94){
#ifdef OASIS_ARCHIVE94
        if(row>=3)page63(row==3 ? MEDIA63 : TONES66);
#else
        if(row==3)page63(MEDIA63);
#endif
        else h->setting_error=!save94(row);
        return;
    }
#endif
    if(page==START63 && row==4)page63(LINK63);
    else if(page==START63)native_change55(action+1);
#ifdef OASIS_MEDIA77
    else if(page==MEDIA63){
#ifdef OASIS_LINKS85
        if(row==3){page63(START63);return;}
#endif
#ifdef OASIS_FIXTURE78
        step78();
#ifdef OASIS_REFRESH80
        /* Offline fixture only. Do not update the page from this tap. */
        return;
#endif
#endif
        page63(MEDIA63);
    }
#endif
#ifdef OASIS_STATUS92
    else if(page==INFO63 && row==4)page63(STATUS92);
#endif
    else if(page==LINK63)page63(row==1 ? MEDIA63 : row==4 ? INFO63 : LINK63);
    else if(page==HOME63 && row==1)h->setting_error=!save_guard62() || !select58(!s->shortcut);
    else if(page==HOME63)native_change55(1);
    else if(page==USB63 && row==2)page63(RESET63);
    else if(page==REVIEW63 && row==4)page63(PANEL61_IMPORT);
    else if((page==PANEL61_IMPORT || page==REVIEW63) && !save_guard62())h->setting_error=1;
#ifdef OASIS_REVIEW76
    else if(page==PANEL61_IMPORT && row==3)
        h->setting_error=!save61(unpack61(&s->data));
#endif
    else if(page==PANEL61_IMPORT && row==4)
        h->setting_error=!select58(s->data.footer-1);
    else manage55(row);
}
