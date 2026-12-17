/* Optional PC-only arithmetic experiment, not selected by the normal viewer.
 * Keep overflow, partial-read, count, stopped-timer and fallback semantics. */
#define gd13my_gptimer_read gd13my_gptimer_read_original
#include "gd13my_block_clock.c"
#undef gd13my_gptimer_read

EXPORT uint64_t gd13my_gptimer_read(void *cpu, uint64_t offset, unsigned size, void *opaque)
{
    GpTimerRead *timer = opaque;
    if (offset == 0x28 && size == 4 && timer->running &&
            timer->ticks_per_second == 32768 && timer->units_per_second == 4500000) {
        uint32_t base = (uint32_t)timer->data[0x28] |
                        ((uint32_t)timer->data[0x29] << 8) |
                        ((uint32_t)timer->data[0x2a] << 16) |
                        ((uint32_t)timer->data[0x2b] << 24);
        uint64_t now = (*timer->clock_units * UINT64_C(32768)) / UINT64_C(4500000);
        uint64_t ticks = now >= timer->epoch ? now - timer->epoch : 0;
        ++timer->reads;
        return base + (uint32_t)ticks;
    }
    return gd13my_gptimer_read_original(cpu, offset, size, opaque);
}

/* Exercise the same exported functions from native code, not ctypes per read.
 * Results are microbenchmarks and do not establish whole-emulator speed. */
EXPORT uint64_t oasis_timer_bench(GpTimerRead *timer, uint64_t count, int candidate)
{
    uint64_t result = 0;
    uint64_t units = *timer->clock_units;
    GpTimerRead local = *timer;
    local.clock_units = &units;
    for (uint64_t i = 0; i < count; ++i) {
        units += 7;
        result += candidate ? gd13my_gptimer_read(0, 0x28, 4, &local)
                            : gd13my_gptimer_read_original(0, 0x28, 4, &local);
    }
    return result;
}
