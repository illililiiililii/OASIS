/* Private newlib heap for one simulation-only decoder DLL. Release on DLL
 * detach, not on codec close: newlib keeps freelists across sessions. */
extern void *LocalAlloc(unsigned flags, unsigned size);
extern void *LocalFree(void *p);
static unsigned char *arena;
static unsigned used;
enum { LIMIT = 4 * 1024 * 1024 };

int i30_ce_entry(void *module, unsigned reason, void *reserved)
{
    (void)module;
    (void)reserved;
    if (reason == 0 && arena) {
        LocalFree(arena);
        arena = 0;
    }
    return 1;
}

void *_sbrk(ptrdiff_t delta)
{
    if (delta > (ptrdiff_t)(LIMIT-used) || delta < -(ptrdiff_t)used)
        return (void *)-1;
    if (!arena) {
        arena = LocalAlloc(0, LIMIT);
        if (!arena)
            return (void *)-1;
    }
    unsigned old = used;
    used += delta;
    return arena + old;
}
