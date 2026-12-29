/* Win64 only. Same live CP15 reads as gd13my_arm.translate, no state cache.
 * The emulator owns the three Unicorn read functions and the engine.
 * Never call a write function here. Permission checks remain in the guest model. */
#include <unicorn/unicorn.h>
#include <stddef.h>

#if !defined(_M_X64) || defined(I30_DEVICE_BUILD)
#error desktop unit test only
#endif
_Static_assert(sizeof(uc_arm_cp_reg)==40 && offsetof(uc_arm_cp_reg,val)==32, "CP15 layout");
_Static_assert(UC_ARM_REG_CP_REG==139, "Unicorn ARM API");

typedef struct {
    uc_err (*reg)(uc_engine *, int, void *);
    uc_err (*batch)(uc_engine *, int *, void **, int);
    uc_err (*mem)(uc_engine *, uint64_t, void *, uint64_t);
} Reader;
typedef struct {
    uint32_t cpsr, pc, lr, kind, l1, l2, pa, valid, op;
} Stop;
_Static_assert(sizeof(Stop)==36, "packed ARM32 values");

static uc_err cp(const Reader *r, uc_engine *u, unsigned crn, unsigned opt, uint32_t *value)
{
    uc_arm_cp_reg item={15,0,0,crn,0,0,opt,0};
    uc_err rc=r->reg(u,UC_ARM_REG_CP_REG,&item);
    *value=(uint32_t)item.val;
    return rc;
}

#if defined(OASIS_READ_PAGE_ONLY)
/* Resolve the supplied address. No instruction fetch or CPU register writes. */
__declspec(dllexport) int oasis_page92(const Reader *r, uc_engine *u, Stop *out, uint32_t va)
{
    uc_err rc;
    *out=(Stop){0,va,0,0,0,0,0,0,0};
#else
__declspec(dllexport) int oasis_observe92(const Reader *r, uc_engine *u, Stop *out)
{
    int ids[]={UC_ARM_REG_CPSR,UC_ARM_REG_PC,UC_ARM_REG_LR};
    uint64_t v[3]={0};
    void *addresses[]={v,v+1,v+2};
    uc_err rc=r->batch(u,ids,addresses,3);
    if(rc)return rc;
    *out=(Stop){(uint32_t)v[0],(uint32_t)v[1],(uint32_t)v[2],0,0,0,0,0,0};
#endif
    uint32_t ctrl=0, sctlr=0, table=0;
    if((rc=cp(r,u,2,2,&ctrl))!=0)return rc;
    if(ctrl&0x80000000u)return 0;
    if((rc=cp(r,u,1,0,&sctlr))!=0)return rc;
    if(!(sctlr&1))return 0;
    unsigned n=ctrl&7;
    unsigned high=(n && (out->pc>>(32-n)));
    if(ctrl&(high?0x20u:0x10u))return 0;
    if((rc=cp(r,u,2,high,&table))!=0)return rc;
    table&=~((1u<<(high?14:14-n))-1);
    uint64_t address=(uint64_t)table+(out->pc>>20)*4u;
    if(r->mem(u,address,&out->l1,4))return 0;
    switch(out->l1&3){
    case 0:
        out->kind=2;
        return 0;
    case 1:
        address=(out->l1&0xfffffc00u)+((out->pc>>12)&255)*4u;
        if(r->mem(u,address,&out->l2,4))return 0;
        if(!(out->l2&2)){
            if(!(out->l2&3))out->kind=4;
            return 0;
        }
        out->kind=3;
        out->pa=(out->l2&0xfffff000u)|(out->pc&4095);
        break;
    case 2:
        if(out->l1&(1u<<18))return 0;
        out->kind=1;
        out->pa=(out->l1&0xfff00000u)|(out->pc&0xfffff);
        break;
    default:
        return 0;
    }
#if !defined(OASIS_READ_PAGE_ONLY)
    if(!(out->cpsr&0x20) && !r->mem(u,out->pa,&out->op,4))out->valid=1;
#endif
    return 0;
}
