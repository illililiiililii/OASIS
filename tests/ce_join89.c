/* Schedule an idle and a busy decoder at the exact .061 shutdown boundary. */
#include <stdint.h>
#include <string.h>
#define OASIS_PC_SW88 1
#define OASIS_PLANE89 1
#define OASIS_STAGE64 1
#define OASIS_COMPACT54 1
#define OASIS_LC78 1
#define LC78_CAPACITY 1024
#define o50(...) ((void)0)
typedef unsigned CE_HANDLE;
typedef struct {
    int (*step)(const uint8_t*,unsigned,unsigned,int16_t*);
} LC50;
static unsigned events, scenario, closes, freed, exited, done, waits, signalled, sleeps, invocations, bad;
static uint32_t (*worker)(void*);
static void *context;
static int16_t buffer[2048];
static uint32_t storage[300];

static void *LocalAlloc(unsigned f,unsigned n) {
    if(n>sizeof(storage)||f!=0x40)return 0;
    for (unsigned i=0;i<300;i++)((volatile uint32_t*)storage)[i]=0;
    return storage;
}
static void LocalFree(void *p) {if(p!=storage||!exited||freed++)bad=1;}
static unsigned CreateEventW(unsigned a,unsigned m,unsigned i,unsigned n) {return ++events;}
static unsigned CreateThread(unsigned a,unsigned b,uint32_t (*fn)(void*),void *p,unsigned f,unsigned l){
    context=p;worker=fn;return 9;
}
static unsigned SetEvent(unsigned h) {
    if(h==1){signalled=!(scenario&1);return signalled;}
    if(h==2){++done;return scenario!=9;}
    if(h==3 && !(scenario&2))return 1;
    return 0;
}
static unsigned WaitForSingleObject(unsigned h,unsigned timeout) {
    if(h==9) {
        if(timeout!=250 || exited)bad=1;
        ++waits;
        if(waits==1 && (scenario&4))return ~0U;
        if(waits==2 && (scenario&4))return 258;
        if(scenario<8)worker(context);
        exited=1;
        return 0;
    }
    if(h==1) {
        if(timeout!=250)bad=1;
        if(signalled){signalled=0;return 0;}
        /* Limit baseline harness execution when both old signals fail. */
        return (scenario&2)?~0U:258;
    }
    if(h==3 && !timeout)return (scenario&2)?258:0;
    bad=1;return ~0U;
}
static void CloseHandle(unsigned h) {if(!exited||!h||closes&(1U<<h))bad=1;closes|=1U<<h;}
static unsigned offered;
static void Sleep(unsigned m){
#if defined(OASIS_YIELD89) || defined(OASIS_PRIME92) || defined(OASIS_GAP92)
    if(!m){
        if(!signalled || done || freed || closes || waits)bad=1;
        ++offered;
        return;
    }
#endif
    if(m!=250)bad=1;
    ++sleeps;
}
static unsigned now92=100;
static unsigned GetTickCount(void){return now92;}
int32_t InterlockedExchange(volatile int32_t *p,int32_t v){int32_t old=*p;*p=v;return old;}
int32_t InterlockedCompareExchange(volatile int32_t *p,int32_t v,int32_t expected){
    int32_t old=*p;if(old==expected)*p=v;return old;
}
#include "../src/ce/experiments/decode65.h"

static int decode(const uint8_t *p,unsigned n,unsigned k,int16_t *dest) {
    if(p[0]!=42||n!=1||k!=1||dest!=buffer)bad=1;
#ifdef OASIS_JOIN89
    if(scenario>=8) {
        /* Publish shutdown while step is still running. The same worker
         * consumes its own wake upon returning from the decoder. */
        Decode65 *job=context;
        if (freed||exited||closes||invocations||!job->pending)bad=1;
        InterlockedExchange(&job->retiring,1);
        signalled=1;
    }
#endif
    ++invocations;dest[0]=125;
    return 4096;
}
int exercise(void) {
#if defined(OASIS_YIELD89) || defined(OASIS_PRIME92) || defined(OASIS_GAP92)
    scenario=1;
    Decode65 *failed=open65();
    LC50 broken={decode};
    uint8_t test=42;
    if(!failed || queue65(failed,&broken,36,0,&test,1,buffer) || offered)return 11;
    join65(failed);
    if(bad||!freed||offered||invocations)return 12;
#endif
    for(scenario=0;scenario<8;++scenario){
        events=closes=freed=exited=done=waits=signalled=sleeps=invocations=bad=0;
        Decode65 *job=open65();
        if(!job)return 1;
        LC50 lc={decode};
        uint8_t input=42;
        /* Queue fields match the FIFO tail of a previously collected AU.
           ready is no longer signalled and that output slot was reused. */
        unsigned saved=scenario;
        scenario=0;
        if(!queue65(job,&lc,36,0,&input,1,buffer))return 2;
        scenario=saved;
        signalled=job->pending=0;buffer[0]=77;
        join65(job);
        if (bad||!exited||!freed||waits!=((scenario&4)?3:1))return 3;
#ifdef OASIS_JOIN89
        if (invocations||done||buffer[0]!=77||events!=2||closes!=518||sleeps!=!!(scenario&4))return 4;
#else
        const unsigned fault=(scenario&3)==2;
        if(invocations!=fault||done!=fault||buffer[0]!=(fault?125:77)||events!=3||closes!=526)return 5;
#endif
    }
#ifdef OASIS_JOIN89
    for(scenario=8;scenario<=9;scenario++) {
        events=closes=freed=exited=done=waits=signalled=sleeps=invocations=bad=0;
        Decode65 *job=open65();
        if(!job)return 6;
        LC50 lc={decode};
        uint8_t input=42;
        unsigned saved=scenario;
        scenario=0;
        if(!queue65(job,&lc,37,1,&input,1,buffer))return 7;
        scenario=saved;
        buffer[0]=11;
        if (worker(job)!=(scenario==9)||!job->pending||job->result!=4096)return 8;
        if (bad||freed||closes||buffer[0]!=125||invocations!=1||done!=1)return 9;
        join65(job);
        if (bad||!freed||!exited||closes!=518||waits!=1||sleeps)return 10;
    }
#endif
#if defined(OASIS_YIELD89) || defined(OASIS_PRIME92) || defined(OASIS_GAP92)
    if(offered!=10)return 13;
#endif
#ifdef OASIS_GAP92
    events=closes=freed=exited=done=waits=signalled=sleeps=invocations=bad=scenario=0;
    Decode65 *test_gap=open65();
    LC50 local={decode};
    if(!test_gap)return 19;
    const unsigned when[]={100,159,219,240,~0U-29,29,89};
    const unsigned expected[]={11,11,12,12,13,13,14};
    for(unsigned i=0;i<7;++i){
        now92=when[i];
        if(!queue65(test_gap,&local,0,0,&test,1,buffer))return 20;
        if(!signalled || offered!=expected[i] || bad)return 21;
        signalled=test_gap->pending=0;
    }
    join65(test_gap);
    if(bad||!freed||invocations||offered!=14)return 22;
#endif
#ifdef OASIS_PRIME92
    events=closes=freed=exited=done=waits=signalled=sleeps=invocations=bad=scenario=0;
    Decode65 *probe=open65();
    LC50 model={decode};
    if(!probe)return 14;
    for(unsigned i=0;i<6;++i){
        /* Simulate owner collection between successful wakeups. */
        if(!queue65(probe,&model,i/2,0,&test,1,buffer))return 15;
        if(!signalled || offered!=11+i/2 || bad)return 16;
        if(queue65(probe,&model,7,0,&test,1,buffer) || offered!=11+i/2)return 17;
        signalled=probe->pending=0;
    }
    join65(probe);
    if(bad||!freed||invocations||offered!=13)return 18;
#endif
    return 0;
}
