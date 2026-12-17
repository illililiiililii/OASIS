/* Separate fault-research clock DLL. The original timer result is unchanged. */
#define gd13my_gptimer_read gd13my_gptimer_read_original
#include "gd13my_block_clock.c"
#undef gd13my_gptimer_read

typedef int (*RegRead)(void *, int, void *);
typedef void (*StackSample)(uint32_t, uint32_t, uint32_t, uint32_t);
static RegRead read_reg;
static StackSample sample_stack;
static int pc_register, lr_register, sp_register, cpsr_register, enabled;
static uint64_t reads, attempts, errors, stride;

EXPORT int oasis_stack_configure(RegRead read_fn, StackSample callback,
        int pc, int lr, int sp, int cpsr, uint64_t period)
{
    if (!read_fn || !callback || !period) return 0;
    read_reg = read_fn; sample_stack = callback;
    pc_register = pc; lr_register = lr; sp_register = sp; cpsr_register = cpsr;
    stride = period; reads = attempts = errors = 0; enabled = 0;
    return 1;
}
EXPORT void oasis_stack_enable(int value) { enabled = !!value; }
EXPORT uint64_t oasis_stack_reads(void) { return reads; }
EXPORT uint64_t oasis_stack_attempts(void) { return attempts; }
EXPORT uint64_t oasis_stack_errors(void) { return errors; }

EXPORT uint64_t gd13my_gptimer_read(void *cpu, uint64_t offset, unsigned size, void *opaque)
{
    uint64_t value = gd13my_gptimer_read_original(cpu, offset, size, opaque);
    if (enabled && read_reg && cpu && offset == 0x28 && size == 4) {
        ++reads;
        if (reads % stride == 0 && attempts < 128) {
            uint32_t pc = 0, lr = 0, sp = 0, cpsr = 0;
            int status = read_reg(cpu, pc_register, &pc);
            status |= read_reg(cpu, lr_register, &lr);
            status |= read_reg(cpu, sp_register, &sp);
            status |= read_reg(cpu, cpsr_register, &cpsr);
            ++attempts;
            if (status) ++errors;
            else sample_stack(pc, lr, sp, cpsr);
        }
    }
    return value;
}
