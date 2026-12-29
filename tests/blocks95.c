/* One offline CPU. Forward every invocation, including zero-size sentinels,
 * to the pinned original clock with its original arguments and owner.
 * The sidecar has no access to guest memory. Never load in a user session. */
#include <stdint.h>
#include <string.h>
#define API __declspec(dllexport)
#define COUNT (1U << 19)
typedef void (*Clock)(void *, uint64_t, uint32_t, void *);
typedef struct {
    uint64_t key, visits, units, loops;
} Row;
static Row table[COUNT];
static Clock original;
static void *owner;
static uint64_t last, failures;
static int prior;

API int start95(Clock block)
{
    if (!block || original) return 0;
    original=block;
    return 1;
}

API void block95(void *cpu, uint64_t pc, uint32_t size, void *clock)
{
    /* Count the exact address AND size. One virtual address can occur in
     * more than one guest context. No attribution to a process or function. */
    const uint64_t key=(pc << 32) | size;
    unsigned at=(unsigned)((key * UINT64_C(11400714819323198485)) >> 45);
    if (!owner) owner=cpu;
    if (owner!=cpu || pc>UINT32_MAX) {
        ++failures;
    } else {
        unsigned n;
        for (n=0; n<96; ++n, at=(at+1)&(COUNT-1)) {
            Row *r=table+at;
            if (!r->visits || r->key==key) {
                r->key=key;
                ++r->visits;
                r->units+=size/4;
                r->loops+=(prior && key==last);
                break;
            }
        }
        if (n==96) ++failures;
        last=key;
        prior=1;
    }
    original(cpu,pc,size,clock);
}

/* Called synchronously from the same emulation thread between guest runs. */
API int read95(void *cpu, Row *out, uint32_t count)
{
    if (!cpu || cpu!=owner || !out || count!=COUNT || failures) return 0;
    memcpy(out,table,sizeof(table));
    return 1;
}
