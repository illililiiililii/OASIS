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
static unsigned live,held,open_count,close_count,fail_publish,fail_close,bad;

CE_HANDLE CreateEventW(void *s,int manual,int initial,const CE_WCHAR *name){
    unsigned bit=name[9]=='M'?1:2;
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
    if(held!=(fail_publish?0:3) || device!=&out)bad++;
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
        wave_lease77(&p);
        if(held!=1)return 1;
        p.audio_output=&out;
        wave_lease77(&p);
        wave_lease77(&p);
        if(held!=(fail_publish?0:3))return 2;
        if(release_audio_output(&p)==fail_close || p.audio_output || p.wave77)return 3;
        if(held!=((fail_close||fail_publish)?0:1))return 4;
        clear61(&p.monitor77);
        clear61(&p.wave77);
        if(held||live||bad||open_count!=close_count)return 5;
    }
    return open_count!=256;
}
