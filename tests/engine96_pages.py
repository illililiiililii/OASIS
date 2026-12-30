"""Tag empty physical code pages for an isolated, strictly single-owner CPU.
All code pages, including the second page of a translated block, revoke the
corresponding tag before publication. No TLB fields or region pointers retained.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine95_tlb import AREA,modify as tlb
from engine96_store import PAGE,TRANSLATE,once

FIELDS=('requests','fresh','recent','published','resident','checked','different','avoided')

API=r'''
extern int oasis_page96(struct uc_struct *uc, ram_addr_t start, unsigned len);
static __declspec(thread) void *pages_owner96;
static __declspec(thread) uint32_t pages_mode96;
static __declspec(thread) uint64_t pages_counts96[8];
static __declspec(thread) uint64_t empty96[8192];

__declspec(dllexport) int begin_pages96(void *owner, uint32_t mode) {
    if (!owner || owner!=tlb_owner95 || pages_owner96 || mode>2) return 0;
    memset(pages_counts96,0,sizeof(pages_counts96));
    memset(empty96,0,sizeof(empty96));
    pages_mode96=mode;
    pages_owner96=owner;
    return 1;
}

__declspec(dllexport) int read_pages96(void *owner, uint64_t *out, uint32_t n, uint32_t end) {
    if (!owner || pages_owner96!=owner || !out || n!=8 || end>1) return 0;
    memcpy(out,pages_counts96,sizeof(pages_counts96));
    if (end) {
        pages_owner96=NULL;
        pages_mode96=0;
    }
    return 1;
}

void publish96(struct uc_struct *uc, ram_addr_t ram) {
    if (pages_owner96==uc && pages_mode96) {
        uint64_t key=ram>>TARGET_PAGE_BITS;
        if (empty96[key%8192]==key+1) {
            empty96[key%8192]=0;
            ++pages_counts96[3];
        }
    }
}

/* This is a negative cache for the translation list only. It is never a
 * permission cache. Mode 1 executes the original path for every store. */
static bool unchanged96(struct uc_struct *uc, ram_addr_t ram, unsigned size) {
    uint64_t key=ram>>TARGET_PAGE_BITS;
    uint64_t *slot=&empty96[key%8192];
    if (pages_counts96[6]) return false;
    ++pages_counts96[0];
    if (*slot!=key+1) {
        if (oasis_page96(uc,ram,size)==2) {
            ++pages_counts96[4];
            return false;
        }
        *slot=key+1;
        ++pages_counts96[1];
    } else {
        ++pages_counts96[2];
    }
    if (pages_mode96==1) {
        ++pages_counts96[5];
        if (oasis_page96(uc,ram,size)==2) ++pages_counts96[6];
        return false;
    }
    ++pages_counts96[7];
    return true;
}
'''

# Address space lookup, current permission, alignment, normal hooks, copy
# on write, watchpoints and device dispatch run unchanged. Only when a
# single aligned RAM write has reached the final clean-page step, reuse
# its existing mapping. In 2.1.4 the exec entry keeps NOTDIRTY and the
# empty-page tlb_unprotect_code's set_dirty_flag is a no-op.
CHECK=r'''    bool ordinary96=pages_owner96==uc && pages_mode96 &&
                (tlb_addr & ~TARGET_PAGE_MASK)==TLB_NOTDIRTY &&
                tlb_addr_write(entry)==tlb_addr && entry->addr_code!=(target_ulong)-1 &&
                !uc->snapshot_level && !uc->size_recur_mem &&
                !HOOK_EXISTS(uc,UC_HOOK_MEM_WRITE) &&
                !HOOK_EXISTS(uc,UC_HOOK_MEM_READ) &&
                !HOOK_EXISTS(uc,UC_HOOK_MEM_READ_AFTER) &&
                mr && mr->ram && (mr->perms & UC_PROT_WRITE) && (mr->perms & UC_PROT_EXEC) &&
                size && size<=8 && !(addr & (size-1));'''
BRANCH=r'''            ram_addr_t ram96=addr+iotlbentry->addr;
            if (!ordinary96 || (ram96 & (size-1)) ||
                !unchanged96(uc,ram96,(unsigned)size)) {
                notdirty_write(env_cpu(env), addr, size, iotlbentry, retaddr, entry);
            }'''


def modify(src):
    c,t=[src/'qemu/accel/tcg'/name for name in ('cputlb.c','translate-all.c')]
    assert sha256(t.read_bytes()).hexdigest()==TRANSLATE
    ref=(src/'qemu/include/exec/ram_addr.h').read_text()
    assert 'static inline void cpu_physical_memory_set_dirty_flag' in ref
    assert ref.split('static inline void cpu_physical_memory_set_dirty_flag',1)[1].split('{',1)[1].split('}',1)[0].strip()==''
    unit=tlb(c.read_bytes()).decode()
    point='static void tlb_mmu_resize_locked(struct uc_struct *uc,'
    unit=once(unit,point,API+'\n'+point)
    point='    if (!uc->size_recur_mem) { // disabling write callback if in recursive call'
    unit=once(unit,point,CHECK+'\n'+point)
    pivot='\nstore_helper(CPUArchState *env, target_ulong addr, uint64_t val,'
    before,after=unit.split(pivot)
    after=once(after,'            notdirty_write(env_cpu(env), addr, size, iotlbentry, retaddr, entry);',BRANCH)
    unit=before+pivot+after
    target=t.read_bytes().decode()
    point='void tb_invalidate_phys_page_fast(struct uc_struct *uc, struct page_collection *pages,'
    target=once(target,point,PAGE+'\n'+point)
    point='    tb->page_addr[n] = page_addr;'
    target=once(target,point,'''    extern void publish96(struct uc_struct *uc, ram_addr_t ram);
    publish96(uc,page_addr);
'''+point)
    return {c:unit.encode(),t:target.encode()}


def instrument(src):
    tag=src.parents[1].name
    if (not __debug__ or src.resolve(strict=True)!=src or src.parents[2]!=AREA or
            src.name!='src' or src.parent.name!='unicorn-2.1.4' or
            not tag.startswith('pages') or not tag[5:].isdecimal()):
        raise ValueError('isolated build required')
    changes=modify(src)
    for p in changes:
        assert p.resolve()==p and p.stat().st_nlink==1
    for p,data in changes.items():
        p.write_bytes(data)


if __name__=='__main__':
    path,=sys.argv[1:]
    instrument(Path(path))
