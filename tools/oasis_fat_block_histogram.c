/* Optional stock FAT research: count block callbacks, never alter execution. */
#define gd13my_clock_block gd13my_clock_block_original
#include "gd13my_block_clock.c"
#undef gd13my_clock_block
#include <string.h>

#define BASE 0xc02c1000ULL
#define LIMIT 0xc02d5000ULL
#define SLOTS ((LIMIT - BASE) / 4)

static uint64_t counts[SLOTS];
static uint64_t total, outside;
static int enabled;

EXPORT void oasis_fat_hist_reset(void)
{
    enabled = 0;
    total = outside = 0;
    memset(counts, 0, sizeof counts);
}
EXPORT void oasis_fat_hist_enable(int value) { enabled = !!value; }
EXPORT uint64_t oasis_fat_hist_total(void) { return total; }
EXPORT uint64_t oasis_fat_hist_outside(void) { return outside; }
EXPORT uint64_t oasis_fat_hist_slots(void) { return SLOTS; }
EXPORT uint64_t oasis_fat_hist_at(uint64_t index) { return index < SLOTS ? counts[index] : 0; }

EXPORT void gd13my_clock_block(void *cpu, uint64_t address, uint32_t size, void *opaque)
{
    if (enabled) {
        ++total;
        if (address >= BASE && address < LIMIT && !(address & 3))
            ++counts[(address - BASE) / 4];
        else
            ++outside;
    }
    gd13my_clock_block_original(cpu, address, size, opaque);
}
