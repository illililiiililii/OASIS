/* One AAC access unit on the CE owner, retaining the normal publication gate. */
#include <stdint.h>
#define OASIS_PC_SW88 1
#define OASIS_PLANE89 1
#define OASIS_STAGE64 1
#define OASIS_COMPACT54 1
#define OASIS_LC78 1
#define OASIS_JOIN89 1
#define OASIS_INLINE90 1
#define OASIS_WORK65 1
#define OASIS_PUMP65 1
#define LC78_CAPACITY 1024
#define MUSIC_DEPTH 3
#define I30_MIX_MEDIA 0
#define STREAMING 5
#define o50(...) ((void)0)
typedef unsigned CE_HANDLE;
typedef struct {
    int (*step)(const uint8_t*,unsigned,unsigned,int16_t*);
    int active;
} LC50;
static unsigned storage[350], calls, freed, commits, fail;
static void *LocalAlloc(unsigned flags,unsigned size) {
    return size<=sizeof(storage) && flags==0x40 ? storage : 0;
}
static void LocalFree(void *p) { if(p==storage) ++freed; }
static unsigned GetTickCount(void){return 10;}
#ifdef OASIS_FAIR90
static unsigned offered;
static void Sleep(unsigned ticks){offered+=ticks?10:1;}
#endif
#include "../src/ce/experiments/decode65.h"
typedef struct {
    unsigned media_head, pending[1];
    int16_t decoded[MUSIC_DEPTH][2048];
} I30TrialChannels;
typedef struct {
    Decode65 *aac65;
    I30TrialChannels *shared_audio;
    LC50 lc;
    unsigned audio_state, audio_focused, audio_output, audio_session;
} Projection;
static I30TrialChannels channels;
static uint8_t input[1025];
static int decode(const uint8_t *p,unsigned n,unsigned k,int16_t *dest) {
    ++calls;
    if(p!=input || n!=1024 || k!=1 || dest!=channels.decoded[0])return -1;
    dest[0]=25;
    return fail ? 4095 : 4096;
}
static int i30_trial_channels_receive(I30TrialChannels *c,unsigned kind,unsigned session,
                                      const uint8_t *data,unsigned bytes) {
    if(c!=&channels || kind || session!=36 || data!=(const uint8_t*)c->decoded[0]
       || bytes!=4096 || *data!=25)return 1;
    ++commits;
    return 0;
}
#include "../src/ce/experiments/publish66.h"
int exercise(void) {
    Decode65 *job=open65();
    Projection v={job,&channels,{decode,1},STREAMING,1,1,36};
    if(!job)return 1;
    int16_t *out=channels.decoded[0];
    if(queue65(job,&v.lc,36,0,input,1025,out) || queue65(job,&v.lc,36,0,input,0,out))return 2;
    if(calls||!queue65(job,&v.lc,36,0,input,1024,out)||!job->pending||calls!=1||commits)return 3;
    if(queue65(job,&v.lc,36,0,input,1024,out)||calls!=1)return 4;
    v.audio_session=37;
    if(publish66(&v)||commits)return 5;
    v.audio_session=36;v.audio_focused=0;
    if(publish66(&v)||commits)return 6;
    v.audio_focused=1;channels.media_head=1;
    if(publish66(&v)||commits)return 7;
    channels.media_head=0;
    if(!publish66(&v)||job->pending||!publish66(&v)||commits!=1)return 8;
    fail=1;
    if(queue65(job,&v.lc,36,0,input,1024,out)||calls!=2||publish66(&v)||commits!=1)return 9;
#ifdef OASIS_FAIR90
    if(offered!=1)return 11;
#endif
    join65(job);
    return freed==1 ? 0 : 10;
}
