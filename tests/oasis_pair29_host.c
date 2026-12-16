/* OASIS host-only lifecycle test. No real files or device access. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "oasis_delta_pair29.h"
#define CHECK(x) do { if(!(x)) {fprintf(stderr,"check failed at line %d\n",__LINE__);exit(2);} } while(0)

static HANDLE inside,release_read;
static Reader27 reader;
static Pair29 pair;
static Record table[3117];
static LONG epoch;
static int blocking;
static long exchange(volatile long *p,long n,long e) {
    return InterlockedCompareExchange(p,n,e);
}
static int fetch(Word d,Word pos,Word n,Byte *dst) {
    CHECK(!d && !pos && n==128);
    if (blocking) {
        CHECK(SetEvent(inside));
        CHECK(WaitForSingleObject(release_read,10000)==WAIT_OBJECT_0);
    }
    memset(dst,42,n);
    return 1;
}
static int unused(Byte *p,Word *n,const Byte *src,Word count) {
    (void)p;(void)n;(void)src;(void)count;
    abort();
}
static Word crc(Word seed,const Byte *p,Word n) {
    CHECK(!seed && n==128 && p[0]==42);
    return 123;
}
static DWORD WINAPI owner(LPVOID unused_arg) {
    (void)unused_arg;
    Byte output[64];
    Request27 q={HEADER27,GetCurrentThreadId(),0,44,&reader,output,0};
    for(Word i=1;i<=1000;i++) {
        q.op=HEADER27;q.epoch=0;q.length=44;
        CHECK(pair29(&pair,&q,exchange) && q.result==i);
        q.op=OPEN27;q.epoch=i;
        CHECK(pair29(&pair,&q,exchange) && q.result==i);
        InterlockedExchange(&epoch,(LONG)i);
        q.op=READ27;q.length=64;
        blocking=1;
        CHECK(pair29(&pair,&q,exchange) && q.result==64 && output[63]==42);
        blocking=0;
        q.op=CLOSE27;
        CHECK(pair29(&pair,&q,exchange));
    }
    return 0;
}
int main(void) {
    table[0].size=128;table[0].crc=123;
    for(Word i=1;i<3117;i++) table[i].pos=i*128;
    reader.index=table;reader.count=3117;reader.payload=1700867;
    reader.fetch=fetch;reader.inflate=unused;reader.crc=crc;
    inside=CreateEventW(NULL,FALSE,FALSE,NULL);
    release_read=CreateEventW(NULL,FALSE,FALSE,NULL);
    CHECK(inside && release_read);
    DWORD id=0;
    HANDLE thread=CreateThread(NULL,0,owner,NULL,0,&id);
    CHECK(thread);
    Byte out[64];
    for(Word i=1;i<=1000;i++) {
        CHECK(WaitForSingleObject(inside,10000)==WAIT_OBJECT_0);
        CHECK((Word)InterlockedCompareExchange(&epoch,0,0)==i);
        for(Word op=1;op<=7;op++) {
            /* Include the matching ID to distinguish contention from an ID reject. */
            Request27 q={op,id,i,44,&reader,out,1};
            CHECK(!pair29(&pair,&q,exchange) && !q.result);
        }
        CHECK(SetEvent(release_read));
    }
    CHECK(WaitForSingleObject(thread,10000)==WAIT_OBJECT_0);
    CHECK(!pair.file.reader && !pair.file.busy && !pair.pending && !reader.cached);
    CHECK(CloseHandle(thread) && CloseHandle(inside) && CloseHandle(release_read));
    puts("{\"threads\":2,\"cycles\":1000,\"busy_rejections\":7000,\"backing\":\"synthetic\"}");
    return 0;
}
