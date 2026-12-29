/* Win64 PC lab only. One ordered exception entry, using the same Unicorn
 * public API as the Python model. No caching and no speculative register access. */
#include <unicorn/unicorn.h>
#include <stddef.h>

#if !defined(_M_X64) || defined(I30_DEVICE_BUILD)
#error Win64 PC comparison only
#endif
_Static_assert(sizeof(uc_arm_cp_reg)==40 && offsetof(uc_arm_cp_reg,val)==32, "CP15 layout");

typedef struct {
    uc_err (*read)(uc_engine *, int, void *);
    uc_err (*write)(uc_engine *, int, const void *);
} Calls;
typedef struct {
    uint32_t vector, failed;
} Result;

__declspec(dllexport) int oasis_entry92(const Calls *api, uc_engine *cpu, Result *out,
                                        uint32_t cpsr, uint32_t pc, unsigned index)
{
    static const struct {
        uint32_t offset, mode, increment, mask;
    } routes[] = {
        {4,0x1b,4,0}, {12,0x17,4,0x100}, {16,0x17,8,0x100}, {24,0x12,4,0x100}
    };
    static const int ids[] = {UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_LR, UC_ARM_REG_PC};
    *out = (Result){0,UC_ARM_REG_CP_REG};
    if (index>=4) return UC_ERR_ARG;
    uc_arm_cp_reg control={15,0,0,1,0,0,0,0};
    uc_err rc=api->read(cpu,UC_ARM_REG_CP_REG,&control);
    if (rc) return rc;
    const uint32_t flags=(uint32_t)control.val;
    uint32_t vector=0xffff0000U;
    if (!(flags & (1U<<13))) {
        uc_arm_cp_reg base={15,0,0,12,0,0,0,0};
        rc=api->read(cpu,UC_ARM_REG_CP_REG,&base);
        if (rc) return rc;
        vector=(uint32_t)base.val & ~31U;
    }
    vector+=routes[index].offset;
    const uint32_t thumb=(flags>>30)&1U;
    const uint32_t mode=(cpsr & ~0x0700fe3fU) | (((flags>>25)&1U)<<9) |
                        (thumb<<5) | 0x80U | routes[index].mode | routes[index].mask;
    const uint64_t values[]={mode,cpsr,(uint32_t)(pc+routes[index].increment),vector|thumb};
    /* Bank selection precedes SPSR and LR. Stop on the first failure. */
    for (unsigned i=0; i<4; ++i) {
        out->failed=(uint32_t)ids[i];
        rc=api->write(cpu,ids[i],&values[i]);
        if (rc) return rc;
    }
    *out = (Result){vector,0};
    return UC_ERR_OK;
}
