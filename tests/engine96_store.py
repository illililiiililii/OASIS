"""Private single-vCPU experiment for RAM stores with no resident translation."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine95_tlb import AREA,modify as tlb_source

TRANSLATE='d9e5abf75d9305ff96f50f8626f956893aba6c1c1b6b9a1bc365481a0015c19a'
FIELDS=('tag_notdirty','tag_mmio','tag_miss','hook_read','hook_after','hook_write',
        'protected_ram','exec_ram','no_descriptor','empty_descriptor','resident','avoided')

API=r'''
extern int oasis_page96(struct uc_struct *uc, ram_addr_t start, unsigned len);
static __declspec(thread) void *store_owner96;
static __declspec(thread) uint32_t store_mode96;
static __declspec(thread) uint64_t store_counts96[12];

__declspec(dllexport) int begin_store96(void *owner, uint32_t mode) {
    if (!owner || owner!=tlb_owner95 || store_owner96 || mode>1) return 0;
    memset(store_counts96,0,sizeof(store_counts96));
    store_mode96=mode;
    store_owner96=owner;
    return 1;
}

__declspec(dllexport) int read_store96(void *owner, uint64_t *out, uint32_t n, uint32_t end) {
    if (!owner || store_owner96!=owner || !out || n!=12 || end>1) return 0;
    memcpy(out,store_counts96,sizeof(store_counts96));
    if (end) {
        store_owner96=NULL;
        store_mode96=0;
    }
    return 1;
}
'''
# This is a synchronous query, never a retained PageDesc. Use the physical
# RAM offset already used by invalidation, including alias translations.
# A page may contain a TB tail even if no block starts there.
PAGE=r'''
int oasis_page96(struct uc_struct *uc, ram_addr_t start, unsigned len)
{
    PageDesc *p;
    if (!len || len>8 || (start & (len-1)) ||
        (start & ~TARGET_PAGE_MASK)>TARGET_PAGE_SIZE-len)
        return 2;
    p=page_find(uc, start >> TARGET_PAGE_BITS);
    if (!p) return 0;
    if (!p->first_tb && !p->code_bitmap && !p->code_write_count) return 1;
    return 2;
}
'''
ENTRY=r'''
    if (store_owner96==env->uc) {
        if (!tlb_hit(env->uc,tlb_addr,addr)) ++store_counts96[2];
        else if (tlb_addr & TLB_MMIO) ++store_counts96[1];
        else if (tlb_addr & TLB_NOTDIRTY) ++store_counts96[0];
        store_counts96[3]+=HOOK_EXISTS(uc, UC_HOOK_MEM_READ);
        store_counts96[4]+=HOOK_EXISTS(uc, UC_HOOK_MEM_READ_AFTER);
        store_counts96[5]+=HOOK_EXISTS(uc, UC_HOOK_MEM_WRITE);
    }'''

# Do not allow direct stores by changing TLB flags. Keep store_helper's
# access, mapping, snapshot, MMIO and guest hook paths. Only avoid building
# the collection when the original invalidation has no translations to visit.
CHECK=r'''    bool skip96=false;
    if (store_owner96==cpu->uc) {
        ++store_counts96[6];
        if (mr && (mr->perms & UC_PROT_EXEC) != 0) {
            int reason=oasis_page96(cpu->uc,ram_addr,size);
            ++store_counts96[7];
            ++store_counts96[8+reason];
            if (store_mode96 && reason!=2 && !cpu->uc->snapshot_level &&
                !HOOK_EXISTS(cpu->uc, UC_HOOK_MEM_READ) &&
                !HOOK_EXISTS(cpu->uc, UC_HOOK_MEM_READ_AFTER) &&
                !HOOK_EXISTS(cpu->uc, UC_HOOK_MEM_WRITE)) {
                if (reason==1) tlb_unprotect_code(cpu->uc,ram_addr);
                ++store_counts96[11];
                skip96=true;
            }
        }
    }
'''


def once(text,key,new):
    if text.count(key)!=1:
        raise ValueError('ambiguous insertion '+key)
    return text.replace(key,new)


def modify(tlb,translate):
    if sha256(translate).hexdigest()!=TRANSLATE or len(FIELDS)!=12:
        raise ValueError('original Unicorn translation required')
    t=translate.decode()
    k='void tb_invalidate_phys_page_fast(struct uc_struct *uc, struct page_collection *pages,'
    t=once(t,k,PAGE+'\n'+k)
    c=tlb_source(tlb).decode()
    k='static void tlb_mmu_resize_locked(struct uc_struct *uc,'
    c=once(c,k,API+'\n'+k)
    k='    if (tlb_owner95==env->uc) ++tlb_counts95[8];'
    c=once(c,k,k+ENTRY)
    k='    if (mr && (mr->perms & UC_PROT_EXEC) != 0) {'
    c=once(c,k,CHECK+k.replace('if (mr','if (!skip96 && mr'))
    return c.encode(),t.encode()


def instrument(path):
    src=path.resolve(strict=True)
    tag=src.parents[1].name
    if (not __debug__ or src!=path or src.parents[2]!=AREA or src.name!='src'
            or src.parent.name!='unicorn-2.1.4' or not tag.startswith('store')
            or not tag[5:].isdecimal()):
        raise ValueError('private extracted source required')
    files=[src/'qemu/accel/tcg'/f for f in ('cputlb.c','translate-all.c')]
    if any(p.resolve()!=p or p.stat().st_nlink!=1 for p in files):
        raise ValueError('unshared source required')
    for p,raw in zip(files,modify(*(p.read_bytes() for p in files)),strict=True):
        p.write_bytes(raw)


if __name__=='__main__':
    source,=sys.argv[1:]
    instrument(Path(source))
