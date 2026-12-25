#include "clip79.h"
static int check(int32_t x)
{
    int64_t v=(int64_t)x*128;
    if(v>INT32_MAX-0x8000) v=INT32_MAX-0x8000;
    if(v<INT32_MIN) v=INT32_MIN;
    return clip79_sample(x)==(int32_t)(v+0x8000);
}

int exercise(void)
{
    volatile int32_t lo=INT32_MIN/128, hi=(INT32_MAX-0x8000)/128;
    if(!check(INT32_MIN)||!check(INT32_MAX))return 1;
    for(int i=-32;i<=32;i++)
        if(!check(lo+i)||!check(hi+i)||!check(i))return 2;
    uint32_t x=47;
    for(unsigned j=0;j<512;j++){
        x=x*1664525u+1013904223u;
        if(!check((int32_t)x)||!check((int32_t)x>>7))return 3;
    }
    return 0;
}
