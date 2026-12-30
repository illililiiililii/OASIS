"""Optional single-thread RAM lookup experiment. Keep the full resolver for comparison."""
from hashlib import sha256
from pathlib import Path
import sys

# The build script runs this module with -I, not as a system installation.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine95_tlb import AREA,modify as tlb_source

PINS={'exec.c':'cd1217667dec694f6a2f4466ee7d5415475b38744f3b389167eb9c4bd1afb215',
      'unicorn_common.h':'107ebb11f7d4c00d58fe5723d18b5a94c4051b9f1116e7ffc81d9c269d890b1f'}
FIELDS=('queries','recent_ram','different')
CODE=r'''
extern MemoryRegion *find_memory_mapping(struct uc_struct *uc, hwaddr address);
static __declspec(thread) void *region_owner95;
static __declspec(thread) uint32_t region_mode95;
static __declspec(thread) uint64_t region_counts95[3];

__declspec(dllexport) int begin_region95(void *owner, uint32_t mode) {
    if (!owner || region_owner95 || mode>2) return 0;
    memset(region_counts95,0,sizeof(region_counts95));
    region_mode95=mode;
    region_owner95=owner;
    return 1;
}

__declspec(dllexport) int read_region95(void *owner, uint64_t *out, uint32_t n, uint32_t end) {
    if (!owner || owner!=region_owner95 || !out || n!=3 || end>1) return 0;
    memcpy(out,region_counts95,sizeof(region_counts95));
    if (end) {
        region_owner95=NULL;
        region_mode95=0;
    }
    return 1;
}

/* The caller wants a region for one byte, not an offset or a transfer size.
 * Always fetch the current dispatch and its own MRU. Do not retain a pointer
 * across accesses. Complex regions and misses go through Unicorn unchanged.
 * Mode 1 returns the reference result even on an exact match. */
MemoryRegion *oasis_region95(struct uc_struct *uc, hwaddr addr) {
    if (region_owner95==uc) {
        ++region_counts95[0];
        if (region_mode95) {
            AddressSpaceDispatch *d=address_space_to_dispatch(&uc->address_space_memory);
            MemoryRegionSection *s=d->mru_section;
            if (s && s!=&d->map.sections[PHYS_SECTION_UNASSIGNED] &&
                section_covers_addr(s,addr) && !s->mr->subpage && memory_region_is_ram(s->mr) &&
                !memory_region_get_iommu(s->mr) && s->mr!=&uc->io_mem_unassigned) {
                MemoryRegion *selected=s->mr;
                ++region_counts95[1];
                if (region_mode95==2) return selected;
                MemoryRegion *ref=find_memory_mapping(uc,addr);
                region_counts95[2]+=ref!=selected;
                return ref;
            }
        }
    }
    return find_memory_mapping(uc,addr);
}
'''


def modify(name,raw):
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError('unmodified release required')
    text=raw.decode('utf8')
    if name=='exec.c':
        key='static MemoryRegionSection *phys_page_find(AddressSpaceDispatch *d, hwaddr addr)'
        new=CODE+'\n'+key
    else:
        key='    uc->memory_mapping = find_memory_mapping;'
        new=('    extern MemoryRegion *oasis_region95(struct uc_struct *, hwaddr);\n'
             '    uc->memory_mapping = oasis_region95;')
    if text.count(key)!=1:
        raise ValueError('unique region lookup required')
    return text.replace(key,new).encode('utf8')


def instrument(path):
    src=path.resolve(strict=True)
    tag=src.parents[1].name
    if (not __debug__ or src!=path or src.parents[2]!=AREA or src.name!='src'
            or src.parent.name!='unicorn-2.1.4' or not tag.startswith('region')
            or not tag[6:].isdecimal()):
        raise ValueError('fresh isolated build required')
    changes={}
    for name in (*PINS,'accel/tcg/cputlb.c'):
        unit=src/'qemu'/name
        if unit.resolve()!=unit or unit.stat().st_nlink!=1:
            raise ValueError('unshared source required')
        raw=unit.read_bytes()
        changes[unit]=modify(name,raw) if name in PINS else tlb_source(raw)
    for unit,data in changes.items():
        unit.write_bytes(data)


if __name__=='__main__':
    source,=sys.argv[1:]
    instrument(Path(source))
