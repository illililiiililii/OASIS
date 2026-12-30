/* Production lease publication and retirement against isolated CE events. */
#define I30_CE_WAVE_NATIVE 1
#define I30_CE_WAVE_CAPTURE 1
#define I30_VIRTUAL_LCD_BENCH 1
#define I30_RUNTIME_ACCELERATION 1
#define I30_VID1_STREAM23 1
#define OASIS_FUSION58 1
#define OASIS_STATUS61 1
#define OASIS_ROUTE77 1
#include "../src/ce/ce_aa_projection.c"

static Projection p;
static I30Playback out;
#ifdef OASIS_ROUTE96_PUBLISH
#define OBSERVED (1U|4U)
#else
#define OBSERVED 1U
#endif
static unsigned live,held,open_count,close_count,fail_publish,fail_close,bad;

CE_HANDLE CreateEventW(void *s,int manual,int initial,const CE_WCHAR *name){
    unsigned bit=name[9]=='M'?1:2;
#ifdef OASIS_ROUTE96_PUBLISH
    if(name[6]=='9')bit=4;
#endif
    if(!manual||initial||(live&bit))bad++;
    live|=bit;
    ++open_count;
    return (CE_HANDLE)bit;
}
int EventModify(CE_HANDLE handle,uint32_t action){
    unsigned bit=(unsigned)handle;
    if(!(live&bit))bad++;
    if(action==3 && fail_publish && bit==2)return 0;
    if(action==3)held|=bit;
    else if(action==2){
#ifdef OASIS_LEASE78
        if(bit==2 && fail_close && (held&1))bad++;
#endif
        held&=~bit;
    }
    else bad++;
    return 1;
}
int CloseHandle(CE_HANDLE handle){
    unsigned bit=(unsigned)handle;
    if(!(live&bit)||(held&bit))bad++;
    ++close_count;
    live&=~bit;
    return 1;
}
void OutputDebugStringW(const CE_WCHAR *text){(void)text;}
void *LocalFree(void *data){bad++;return data;}
MMRESULT i30_playback_release(I30Playback *device){
#ifdef OASIS_LEASE78
    /* Yield in a synchronous close. A concurrent snapshot must not
     * announce a free device before the caller knows the result. */
    if(held!=(fail_publish?0:OBSERVED+2) || device!=&out)bad++;
#else
    if((held&2)||device!=&out)bad++;
#endif
    return fail_close?WAVERR_STILLPLAYING:MMSYSERR_NOERROR;
}
int exercise(void){
    for(unsigned n=0;n<128;n++){
        fail_close=n&1;
        fail_publish=n&2;
        p.monitor77=publish61(L"OASIS.77.Monitor");
#ifdef OASIS_ROUTE96_PUBLISH
        const CE_WCHAR *route=music_path96(1,n&4,(n&4)?0:(n&8));
        if(!route || route[14]!=((n&4)?'U':'B') ||
           (!(n&4) && !!route[16]!=!!(n&8)) ||
           music_path96(0,1,0)||music_path96(1,1,1))return 6;
        p.route96=publish61(route);
#endif
        wave_lease77(&p);
        if(held!=OBSERVED)return 1;
        p.audio_output=&out;
        wave_lease77(&p);
        wave_lease77(&p);
        if(held!=(fail_publish?0:OBSERVED+2))return 2;
        if(release_audio_output(&p)==fail_close || p.audio_output || p.wave77)return 3;
        if(held!=((fail_close||fail_publish)?0:OBSERVED))return 4;
        retire_monitor77(&p);
        clear61(&p.wave77);
        if(held||live||bad||open_count!=close_count)return 5;
    }
    return open_count!=(OBSERVED==1?256:384);
}
