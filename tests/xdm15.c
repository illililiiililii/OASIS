/* Offline single-owner IVIDDEC2 lease prototype. NOT the .061 VID1 ABI. */
#include <stdint.h>
#ifdef I30_DEVICE_BUILD
#error Do not bind XDM IDs to OEM address-only replies
#endif
enum { POOL=8, IDS=20, CODEC=1, DISPLAY=2, PRESENTED=4 };
typedef struct { uint32_t token, flags; } Entry;
typedef struct { uint32_t epoch, next, busy, failed; Entry slot[POOL]; } Ledger;

/* Every submitted output allocation gets a fresh, nonzero inputID. Caller
 * serializes all operations and must establish DMA quiescence before reset. */
uint32_t reserve15(Ledger *s, uint32_t epoch, uint32_t index)
{
    if (!epoch || epoch!=s->epoch || s->failed || s->busy || index>=POOL ||
        (s->slot[index].flags & (CODEC|DISPLAY)) || s->next>=0x7fffffffU) return 0;
    s->slot[index]=(Entry){++s->next,CODEC};
    return s->next;
}

static Entry *lookup15(Ledger *s,uint32_t id)
{
    for (unsigned i=0;i<POOL;i++)
        if (s->slot[i].token==id && id) return &s->slot[i];
    return 0;
}

/* Only for a successful, bounded process response. A failed transaction
 * quarantines all leases. Publish display work only after this returns 1. */
int complete15(Ledger *s,uint32_t epoch,const int32_t out[IDS],
               const int32_t released[IDS],uint32_t busy)
{
    if (!epoch || epoch!=s->epoch || s->failed) return 0;
    Ledger staged=*s;
    if (busy>1 || !out || !released) goto fault;
    for (unsigned i=0;i<IDS && out[i];i++) {
        Entry *p=lookup15(&staged,out[i]);
        if (!p || p->flags!=CODEC) goto fault;
        p->flags|=DISPLAY|PRESENTED;
    }
    for (unsigned i=0;i<IDS && released[i];i++) {
        Entry *p=lookup15(&staged,released[i]);
        if (!p || !(p->flags & CODEC)) goto fault;
        p->flags &= ~CODEC;
    }
    staged.busy=busy;
    *s=staged;
    return 1;
fault:
    s->failed=1;
    return 0;
}

/* Requires the fence for the last reader, not submission or wire ACK. */
int retire15(Ledger *s, uint32_t epoch, uint32_t id)
{
    if (!epoch || epoch!=s->epoch || s->failed) return 0;
    Entry *p=lookup15(s,id);
    if (!p || !(p->flags & DISPLAY)) return 0;
    p->flags &= ~DISPLAY;
    return 1;
}
