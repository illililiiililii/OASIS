/* Offline PC board test. Runs at existing service boundaries only. */
#include <stdint.h>
#include <stddef.h>
#define API __declspec(dllexport)
typedef void (*Service)(void *,uint64_t,uint32_t,void *);
typedef int (*Read)(void *,int,void *);
typedef struct {
    uint64_t units,service_at,prefetch_pc,watch_vfp;
    Service service;
} Clock;

typedef struct {
    Clock *clock;
    void *cpu;
    Service fallback;
    Read read;
    uint64_t irq,io,epoch,rate,hz;
    uint64_t checked,negative,masked,crossings;
    uint32_t reg,counter,previous,match,running,compare;
    uint32_t armed,dirty,shadow,predicted;
} Gate;

/* One private process, one CPU owner. No asynchronous producers. */
static Gate *owner;

static int negative(Gate *g,uint64_t pc) {
    Clock *c=g->clock;
    uint64_t now=c->units;
    uint32_t cpsr,count;
    if (!g->armed || now<g->irq || now>=g->io || c->service_at!=g->irq ||
        pc==c->prefetch_pc || c->watch_vfp || now>UINT64_MAX/g->hz ||
        now>UINT64_MAX-1024) return 0;
    ++g->checked;
    if (g->read(g->cpu,(int)g->reg,&cpsr)) return 0;
    if (cpsr&0x80) {
        ++g->masked;
    } else {
        count=g->counter;
        if (g->running) count+=(uint32_t)(now*g->hz/g->rate-g->epoch);
        uint32_t distance=g->match-g->previous;
        if (g->compare && distance && distance<=count-g->previous) {
            ++g->crossings;
            return 0; /* The original timer owns every latch, even under masking. */
        }
        g->previous=count;
    }
    ++g->negative;
    g->irq=now+1024;
    return 1;
}

static void dispatch(void *cpu,uint64_t pc,uint32_t size,void *opaque) {
    Gate *g=owner;
    if (g->clock==opaque && g->cpu==cpu && negative(g,pc)) {
        if (!g->shadow) {
            g->clock->service_at=g->irq<g->io ? g->irq:g->io;
            g->dirty=1;
            return;
        }
        g->predicted=1;
    }
    g->fallback(cpu,pc,size,opaque);
}

API int begin94(Gate *g,size_t bytes,size_t clock_size) {
    if (!g || owner || bytes!=sizeof(Gate) || clock_size!=sizeof(Clock) ||
        !g->cpu || !g->read || !g->clock || !g->clock->service || !g->hz || !g->rate) return 0;
    g->fallback=g->clock->service;
    owner=g;
    g->clock->service=dispatch;
    return 1;
}

API int finish94(Gate *g) {
    if (!g || g!=owner || g->clock->service!=dispatch) return 0;
    g->clock->service=g->fallback;
    owner=NULL;
    return 1;
}
