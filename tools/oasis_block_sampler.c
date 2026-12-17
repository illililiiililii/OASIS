/* Optional PC research: observe a sparse subset of block service entries. */
#define gd13my_clock_block gd13my_clock_block_original
#include "gd13my_block_clock.c"
#undef gd13my_clock_block

typedef void (*Sample)(uint64_t, uint32_t, uint64_t);
static Sample callback;
static uint64_t stride, eligible, samples;
static int enabled;

EXPORT int oasis_block_sample_configure(Sample fn, uint64_t period)
{
    if (!fn || !period) return 0;
    callback = fn; stride = period; eligible = samples = 0; enabled = 0;
    return 1;
}
EXPORT void oasis_block_sample_enable(int value) { enabled = !!value; }
EXPORT uint64_t oasis_block_sample_eligible(void) { return eligible; }
EXPORT uint64_t oasis_block_sample_count(void) { return samples; }

EXPORT void gd13my_clock_block(void *cpu, uint64_t address, uint32_t size, void *opaque)
{
    BlockClock *clock = opaque;
    if (enabled && callback && cpu && !clock->watch_vfp && address != clock->prefetch_pc &&
            clock->units + size / 4 >= clock->service_at) {
        ++eligible;
        if (eligible % stride == 0 && samples < 4096) {
            ++samples;
            callback(address, size, clock->units + size / 4);
        }
    }
    gd13my_clock_block_original(cpu, address, size, opaque);
}
