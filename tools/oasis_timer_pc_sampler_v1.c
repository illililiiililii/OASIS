/* Research-only native GPTIMER1 read sampling. It returns the unmodified
 * existing emulator value and never writes guest registers or memory. */
#define gd13my_gptimer_read gd13my_gptimer_read_original
#include "gd13my_block_clock.c"
#undef gd13my_gptimer_read

typedef int (*RegRead)(void *, int, void *);
typedef struct { uint64_t pc, units, read_index; } TimerSample;
enum { SAMPLE_CAPACITY = 4096 };
static RegRead read_reg;
static int pc_register;
static uint64_t stride, reads, errors, used;
static int enabled;
static TimerSample samples[SAMPLE_CAPACITY];

EXPORT int oasis_timer_sampler_configure(RegRead read_fn, int reg, uint64_t period)
{
    if (!read_fn || !period) return 0;
    read_reg = read_fn; pc_register = reg; stride = period;
    reads = errors = used = 0; enabled = 0;
    return 1;
}

EXPORT void oasis_timer_sampler_enable(int value) { enabled = !!value; }
EXPORT uint64_t oasis_timer_sampler_reads(void) { return reads; }
EXPORT uint64_t oasis_timer_sampler_errors(void) { return errors; }
EXPORT uint64_t oasis_timer_sampler_count(void) { return used; }
EXPORT const TimerSample *oasis_timer_sampler_data(void) { return samples; }

EXPORT uint64_t gd13my_gptimer_read(void *cpu, uint64_t offset, unsigned size, void *opaque)
{
    uint64_t value = gd13my_gptimer_read_original(cpu, offset, size, opaque);
    if (enabled && read_reg && cpu && offset == 0x28 && size == 4) {
        ++reads;
        if (reads % stride == 0 && used < SAMPLE_CAPACITY) {
            uint32_t pc = 0;
            int status = read_reg(cpu, pc_register, &pc);
            if (status) ++errors;
            else {
                GpTimerRead *timer = opaque;
                samples[used].pc = pc;
                samples[used].units = *timer->clock_units;
                samples[used].read_index = reads;
                ++used;
            }
        }
    }
    return value;
}
