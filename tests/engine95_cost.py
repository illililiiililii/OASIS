"""Passive counts for an isolated Unicorn 2.1.4 ARM worker built from the pinned archive."""
from hashlib import sha256
from pathlib import Path
import sys

AREA=Path(__file__).resolve().parents[2]/'Workspace/astra92/engine'
UNITS={'translate-all.c':'d9e5abf75d9305ff96f50f8626f956893aba6c1c1b6b9a1bc365481a0015c19a',
       'cpu-exec.c':'03650a375bcc0dbe3d525dc2e276e4051b2f66fcf818af34cae0b45f3b1c1867'}
FIELDS='frequency lookup miss attempted completed temporary duplicate invalidated flush code_bytes intermediate backend total'.split()
# Owner-thread-only. Aggregate counts leave the DLL between emulation calls.
DECL=r'''
__declspec(thread) void *owner95;
__declspec(thread) uint64_t cost95[13];

static uint64_t host95(void) {
    LARGE_INTEGER now;
    QueryPerformanceCounter(&now);
    return now.QuadPart;
}

__declspec(dllexport) int begin_cost95(void *owner) {
    LARGE_INTEGER rate;
    if (!owner || owner95 || !QueryPerformanceFrequency(&rate)) return 0;
    memset(cost95, 0, sizeof(cost95));
    cost95[0] = rate.QuadPart;
    owner95 = owner;
    return 1;
}

__declspec(dllexport) int read_cost95(void *owner, uint64_t *out, uint32_t n, uint32_t end) {
    if (!owner || owner95 != owner || !out || n != 13 || end > 1) return 0;
    memcpy(out, cost95, sizeof(cost95));
    if (end) owner95 = NULL;
    return 1;
}
'''
EXTERN=r'''
extern __declspec(thread) void *owner95;
extern __declspec(thread) uint64_t cost95[13];
'''


def instrument(path,*,verify=False):
    src=path.resolve(strict=True)
    if (not __debug__ or src!=path or src.parents[2]!=AREA or src.name!='src'
            or src.parent.name!='unicorn-2.1.4' or not src.parents[1].name.startswith('cost')
            or not src.parents[1].name[4:].isdecimal() or len(FIELDS)!=13):
        raise ValueError('fresh isolated cost study required')
    def edit(unit,items):
        file=src/'qemu/accel/tcg'/unit
        if file.resolve()!=file or file.stat().st_nlink!=1:
            raise ValueError('unshared input required')
        raw=file.read_bytes()
        if sha256(raw).hexdigest()!=UNITS[unit]:
            raise ValueError('unmodified release required')
        s=raw.decode('utf8')
        for key,before,after in items:
            if s.count(key)!=1:
                raise ValueError('missing or ambiguous site '+key)
            s=s.replace(key,before+key+after)
        return file,s
    a=edit('translate-all.c',[
        ('static void do_tb_flush(CPUState *cpu, run_on_cpu_data tb_flush_count)',DECL,''),
        ('    tb->cflags = tb->cflags | CF_INVALID;','    if (owner95 == uc) ++cost95[7];\n',''),
        ('    int gen_code_size, search_size, max_insns;','',r'''
    const int counted95 = owner95 == cpu->uc;
    uint64_t enter95 = 0, mid95 = 0, emit95 = 0, back95 = 0;
    if (counted95) { ++cost95[3]; enter95 = host95(); }
'''),
        ('    gen_intermediate_code(cpu, tb, max_insns);','    if (counted95) mid95 = host95();\n',
         '\n    if (counted95) emit95 = host95();'),
        ('    gen_code_size = tcg_gen_code(tcg_ctx, tb);','','\n    if (counted95) back95 = host95();'),
        ('    existing_tb = tb_link_page(cpu->uc, tb, phys_pc, phys_page2);','',r'''
    if (counted95) {
        ++cost95[4];
        cost95[5] += !!(cflags & CF_NOCACHE);
        cost95[6] += existing_tb != tb;
        cost95[9] += gen_code_size;
        cost95[10] += emit95 - mid95;
        cost95[11] += back95 - emit95;
        cost95[12] += host95() - enter95;
    }
'''),
        ('    if (cpu->uc->tcg_ctx->tb_ctx.tb_flush_count != tb_flush_count.host_int) {\n        goto done;\n    }',
         '','\n    if (owner95 == cpu->uc) ++cost95[8];')])
    b=edit('cpu-exec.c',[
        ('static inline TranslationBlock *tb_find(CPUState *cpu,',EXTERN,''),
        ('    tb = tb_lookup__cpu_state(cpu, &pc, &cs_base, &flags, cf_mask);','',r'''
    if (owner95 == uc) {
        ++cost95[1];
        cost95[2] += tb == NULL;
    }
''')])
    if verify:
        return
    for file,text in (a,b):
        file.write_bytes(text.encode('utf8'))


if __name__=='__main__':
    source,=sys.argv[1:]
    instrument(Path(source))
