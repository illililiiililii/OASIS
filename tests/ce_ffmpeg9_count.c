/* Offline Unicorn block-hook callback. No guest state or host APIs accessed. */
#include <stdint.h>

__declspec(dllexport) void count9(void *cpu, uint64_t pc, uint32_t size, uint64_t *slot)
{
    (void)cpu;
    (void)pc;
    *slot += size;
}

int _DllMainCRTStartup(void *module, unsigned reason, void *reserved)
{
    (void)module;
    (void)reason;
    (void)reserved;
    return 1;
}
