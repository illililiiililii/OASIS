/* Enhanced offline CE trial only. No MICOM or power control. */
#include "chime66.h"
#define I30_CE_WAVE_NATIVE 1
#include "../ce_wave.h"
extern void Sleep(U);
enum { TONES66=17 };
static const W key66[]=L"Chime66";

static int read66(int missing){
    H k;
    int rc=RegOpenKeyExW(HOME_USER_REGISTRY,startup_key,0,0,&k);
    if(rc)return rc==2 ? missing : -1;
    U value=64,type=0,n=4;
    rc=RegQueryValueExW(k,key66,0,&type,&value,&n);
    if(RegCloseKey(k))return -1;
    if(rc==2)return missing;
    return !rc && type==REG_DWORD && n==4 && value<=C66_MASK ? (int)value : -1;
}
static int store66(U next){
    H k;
    U created;
    if(next>C66_MASK || !save_guard62() || !owns55() || read66(0)!=settings55.tones ||
       RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&k,&created))return 0;
    int ok=owns55() && save_guard62() && !RegSetValueExW(k,key66,0,REG_DWORD,&next,4);
    if(RegCloseKey(k) || !ok || read66(-1)!=(int)next)return 0;
    settings55.tones=(uint8_t)next;
    return 1;
}
typedef struct { WAVEHDR h; int16_t samples[C66_FRAMES*2]; } Sound66;
static void cancel66(void){
    settings55.taps=0;
    InterlockedCompareExchange(&settings55.playing66,2,1);
}
static U preview66(void *arg){
    U prefs=(uintptr_t)arg;
    Sound66 *p=LocalAlloc(0x40,sizeof(*p));
    HWAVEOUT wave=0;
    static const WAVEFORMATEX f={1,2,48000,192000,4,16,0};
    int ok=0;
    if(!p)goto done;
    render66(p->samples,prefs&63,prefs>>6);
    p->h.lpData=(char*)p->samples;
    p->h.dwBufferLength=sizeof(p->samples);
    if(settings55.playing66!=1 || waveOutOpen(&wave,WAVE_MAPPER,&f,0,0,0))goto done;
    OutputDebugStringW(L"O66 open\r\n");
    if(!waveOutPrepareHeader(wave,&p->h,sizeof(p->h))){
        if(settings55.playing66==1 && !waveOutWrite(wave,&p->h,sizeof(p->h))){
            OutputDebugStringW(L"O66 write\r\n");
            volatile WAVEHDR *header=&p->h;
            U start=GetTickCount();
            for(int i=0;i<C66_DURATION/10+40 && settings55.playing66==1;i++){
                if((header->dwFlags&(WHDR_INQUEUE|WHDR_DONE))==WHDR_DONE){ok=1;break;}
                if(GetTickCount()-start>=C66_DURATION+300U)break;
                Sleep(10);
            }
            if(!ok){
                if(settings55.playing66!=1)OutputDebugStringW(L"O66 cancel\r\n");
                else if((header->dwFlags&(WHDR_INQUEUE|WHDR_DONE))==WHDR_DONE)ok=1;
                else OutputDebugStringW(L"O66 timeout\r\n");
                if(!ok && waveOutReset(wave))goto quarantine;
            }
        }
        if(waveOutUnprepareHeader(wave,&p->h,sizeof(p->h)))goto quarantine;
    }
    if(waveOutClose(wave))goto quarantine;
done:
    if(p)LocalFree(p);
    OutputDebugStringW(ok?L"O66 done\r\n":L"O66 stopped\r\n");
    InterlockedExchange(&settings55.playing66,0);
    return 0;
quarantine:
    OutputDebugStringW(L"O66 outstanding\r\n");
    InterlockedExchange(&settings55.playing66,3);
    return 1;
}
static int change66(int a){
    Settings55 *s=&settings55;
    U v=s->tones;
    if(s->invalid66 || s->playing66==3 || !owns55() || !save_guard62())return 0;
    if(a==11 || a==12){
        if(observe61() || InterlockedCompareExchange(&s->playing66,1,0))return 0;
        H t=CreateThread(0,0,preview66,(void*)(uintptr_t)(v|(a==12?64:0)),0,0);
        if(!t){InterlockedExchange(&s->playing66,0);return 0;}
        return CloseHandle(t)!=0;
    }
    if(a<1 || a>5)return 0;
    return store66(a==4 ? (v+16)&63 : v^(a==1?8:a==2?1:a==3?2:4));
}
static void panel66(H dc){
    static const W *const labels[]={L"테마  ·  대체음",L"웰컴",L"굿바이",L"재생 음량",L"종료 지연"};
    static const W *const level[]={L"25%",L"50%",L"75%",L"100%"};
    U v=settings55.tones;
    for(int i=0;i<5;i++){
        int y=142+i*54;
        const W *val=i==0 ? (v&8?L"제네시스":L"현대") : i==3 ? level[v>>4] :
                       v&(i==1?1:i==2?2:4) ? L"켜짐" : L"꺼짐";
        H font=home_state.clock_body;
        if(home_state.clock_pressed==i+1)i30_ui_fill(dc,(CeRect){24,y,594,y+52},I30_UI_HEADER);
        i30_ui_text(dc,font,labels[i],(CeRect){44,y,395,y+52},I30_UI_TEXT,0);
#ifdef OASIS_CONTROLS111
        int kind=settings55.invalid66?BUTTON111:i==0 || i==3?CYCLE111:
                 v&(i==1?1:i==2?2:4)?ON111:OFF111;
        control111(dc,(CeRect){400,y+3,590,y+49},settings55.invalid66?L"확인 필요":val,
                   kind,home_state.clock_pressed==i+1);
#else
        i30_ui_text(dc,font,settings55.invalid66?L"확인 필요":val,(CeRect){400,y,590,y+52},0xffd582,I30_UI_CENTER);
#endif
        if(i==1 || i==2){
            CeRect r={604,y+2,776,y+50};
            paint_action_surface(dc,r,home_state.clock_pressed==10+i,0);
            i30_ui_text(dc,font,L"미리 듣기",r,I30_UI_TEXT,I30_UI_CENTER);
        }
        i30_ui_fill(dc,(CeRect){44,y+52,756,y+53},I30_UI_RULE);
    }
    i30_ui_text(dc,home_state.clock_body,
#ifdef OASIS_PAIR70
                L"최대 4초 지연 · 전원 차단 시 재생이 중단됩니다",
#else
                L"최대 0.6초 지연 · 전원 차단 시 재생이 중단됩니다",
#endif
                (CeRect){24,415,776,477},I30_UI_WARNING,I30_UI_CENTER);
}
