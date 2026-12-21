/* Single-owner scalar PC DLL. Keep the newlib address range stable through
 * detach, including blocks returned to newlib's own free list. */
extern void *VirtualAlloc(void *,unsigned,unsigned,unsigned);
extern int VirtualFree(void *,unsigned,unsigned);
static unsigned char *arena;
static unsigned used, committed, denied;

static void *refused48(void)
{
    denied=1;
    return (void *)-1;
}
enum { LIMIT=4*1024*1024, CHUNK=65536, RESERVE=0x2000, COMMIT=0x1000, RELEASE=0x8000 };

int i30_ce_entry(void *module,unsigned reason,void *reserved)
{
    (void)module;
    (void)reserved;
    if(reason==0 && arena){
        if(!VirtualFree(arena,0,RELEASE))return 0;
        arena=0;
        committed=used=0;
    }
    return 1;
}

void *_sbrk(ptrdiff_t delta)
{
    if(delta>(ptrdiff_t)(LIMIT-used) || delta<-(ptrdiff_t)used)return refused48();
    if(!arena){
        arena=VirtualAlloc(0,LIMIT,RESERVE,4);
        if(!arena)return refused48();
    }
    unsigned next=used+delta;
    if(next>committed){
        unsigned high=(next+CHUNK-1)&~(CHUNK-1);
        unsigned char *start=arena+committed;
        if(VirtualAlloc(start,high-committed,COMMIT,4)!=start)return refused48();
        committed=high;
    }
    unsigned char *prev=arena+used;
    used=next;
    return prev;
}
