"""Observe the software TLB on a single independent PC ARM thread, Unicorn 2.1.4."""
from hashlib import sha256
from pathlib import Path
import sys

AREA=Path(__file__).resolve().parents[2]/'Workspace/astra92/engine'
SOURCE='902fe74afe0a88d33353cebcd73c98e739835eab37d8df76b096a8aeb2a9cb0e'
FIELDS=('flush_contexts','entries_cleared','used_before','resize_requests','victim_search',
        'victim_found','fill','load_helper','store_helper','code_helper','floor_requests')

# Only the table allocation at a normal context flush may change. All guest
# accesses, tag/permission checks, mapping changes and flushes stay in place.
API=r'''
static __declspec(thread) void *tlb_owner95;
static __declspec(thread) uint32_t tlb_floor95;
static __declspec(thread) uint64_t tlb_counts95[11];

__declspec(dllexport) int begin_tlb95(void *owner, uint32_t minimum) {
    if (!owner || tlb_owner95 ||
        (minimum && minimum!=512 && minimum!=1024 && minimum!=2048)) return 0;
    memset(tlb_counts95,0,sizeof(tlb_counts95));
    tlb_floor95=minimum;
    tlb_owner95=owner;
    return 1;
}

__declspec(dllexport) int read_tlb95(void *owner, uint64_t *out, uint32_t n, uint32_t end) {
    if (!owner || tlb_owner95!=owner || !out || n!=11 || end>1) return 0;
    memcpy(out,tlb_counts95,sizeof(tlb_counts95));
    if (end) {
        tlb_owner95=NULL;
        tlb_floor95=0;
    }
    return 1;
}
'''
RESIZE=r'''    if (tlb_owner95==uc) {
        ++tlb_counts95[0];
        tlb_counts95[2]+=desc->n_used_entries;
        if (new_size<tlb_floor95) {
            new_size=tlb_floor95;
            ++tlb_counts95[10];
        }
        tlb_counts95[3]+=new_size!=old_size;
    }
'''


def modify(data):
    if sha256(data).hexdigest()!=SOURCE or len(FIELDS)!=11:
        raise ValueError('original Unicorn cputlb.c required')
    text=data.decode('utf8')
    def add(at,fragment,*,before=False):
        nonlocal text
        if text.count(at)!=1:
            raise ValueError('ambiguous instrumentation site '+at)
        text=text.replace(at,fragment+at if before else at+fragment)
    add('static void tlb_mmu_resize_locked(struct uc_struct *uc,',API,before=True)
    add('    if (new_size == old_size) {',RESIZE,before=True)
    add('    tlb_mmu_resize_locked(env->uc, desc, fast, now);',
        '\n    if (tlb_owner95==env->uc) tlb_counts95[1]+=tlb_n_entries(fast);')
    add('    size_t vidx;\n\n    // assert_cpu_is_self(env_cpu(env));',
        '\n    if (tlb_owner95==env->uc) ++tlb_counts95[4];')
    add('        if (cmp == page) {','\n            if (tlb_owner95==env->uc) ++tlb_counts95[5];')
    add('    CPUClass *cc = CPU_GET_CLASS(cpu);','\n    if (tlb_owner95==cpu->uc) ++tlb_counts95[6];')
    add('            FullLoadHelper *full_load)\n{',
        '\n    if (tlb_owner95==env->uc) ++tlb_counts95[code_read ? 9 : 7];')
    add('    target_ulong tlb_addr = tlb_addr_write(entry);',
        '\n    if (tlb_owner95==env->uc) ++tlb_counts95[8];')
    return text.encode('utf8')


def instrument(path):
    src=path.resolve(strict=True)
    tag=src.parents[1].name
    file=src/'qemu/accel/tcg/cputlb.c'
    if (not __debug__ or src!=path or src.parents[2]!=AREA or src.name!='src'
            or src.parent.name!='unicorn-2.1.4' or not tag.startswith('tlb')
            or not tag[3:].isdecimal() or file.resolve()!=file or file.stat().st_nlink!=1):
        raise ValueError('fresh private build required')
    file.write_bytes(modify(file.read_bytes()))


if __name__=='__main__':
    source,=sys.argv[1:]
    instrument(Path(source))
