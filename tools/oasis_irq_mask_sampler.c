/* PC-only observational block-clock DLL: original block service is unchanged. */
#define gd13my_clock_block gd13my_clock_block_original
#include "gd13my_block_clock.c"
#undef gd13my_clock_block

typedef int (*RegRead)(void *, int, void *);
static RegRead read_reg;
static int cpsr_register, enabled;
static uint64_t stride, eligible, masked, unmasked, errors;

EXPORT int oasis_irq_sample_configure(RegRead read_fn, int cpsr, uint64_t period)
{
    if (!read_fn || !period) return 0;
    read_reg = read_fn; cpsr_register = cpsr; stride = period;
    eligible = masked = unmasked = errors = 0; enabled = 0;
    return 1;
}
EXPORT void oasis_irq_sample_enable(int value) { enabled = !!value; }
EXPORT uint64_t oasis_irq_sample_eligible(void) { return eligible; }
EXPORT uint64_t oasis_irq_sample_masked(void) { return masked; }
EXPORT uint64_t oasis_irq_sample_unmasked(void) { return unmasked; }
EXPORT uint64_t oasis_irq_sample_errors(void) { return errors; }

EXPORT void gd13my_clock_block(void *cpu, uint64_t address, uint32_t size, void *opaque)
{
    BlockClock *clock = opaque;
    /* Eligible means any scheduled service, not necessarily an IRQ deadline.
     * Exclude exception-watch entries which could alter CPSR before poll_irq. */
    if (enabled && read_reg && cpu && !clock->watch_vfp && address != clock->prefetch_pc &&
            clock->units + size / 4 >= clock->service_at) {
        ++eligible;
        if (eligible % stride == 0) {
            uint32_t cpsr = 0;
            if (read_reg(cpu, cpsr_register, &cpsr)) ++errors;
            else if (cpsr & 0x80) ++masked;
            else ++unmasked;
        }
    }
    gd13my_clock_block_original(cpu, address, size, opaque);
}
