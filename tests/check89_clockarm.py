"""Observe only the two elapsed times at the ARM clock consistency check."""
from struct import unpack_from
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R5

# Integer conversion to ms, then both 2000 ms comparisons. Do not infer
# elapsed guest ms from host CPU time or the simulated 32 kHz timer.
_COMPARE=bytes.fromhex('085045e0935a25e0fa3fa0e3930505e07d3e80e2030055e1')
_SECOND=bytes.fromhex('7d5e85e2050050e1')


def compare_site(pe,*,external104=False,worker194=False,r12=False,r13=False,attach=False,owned=False):
    if owned and (not r13 or attach):raise ValueError('R14 observer requires separate owner')
    if attach and not r13:raise ValueError('attach requires R13')
    if r13 and (not worker194 or r12):
        raise ValueError('R13 requires its own isolated worker')
    if r12 and not worker194:
        raise ValueError('R12 requires the isolated worker')
    if worker194 and external104:
        raise ValueError('select one clock profile')
    image=pe.get_memory_mapped_image()
    # The isolated external-music build assigns the day interval to r11
    # and the starting second to r9. The measured pair stays in r0/r5.
    # Require this exact alternate sequence only for that one profile.
    sequence=_COMPARE
    if external104 or worker194:
        sequence=bytes.fromhex('095045e0935b25e0fa3fa0e3930505e07d3e80e2030055e1')
    if image.count(sequence)!=1:raise ValueError('missing or ambiguous ARM clock comparison')
    pc=image.index(sequence)+16
    expected=0x578c if owned else 0x573c if attach else 0x55b4 if r13 else 0x554c if r12 else 0x5534 if worker194 else 0x62a4
    if (external104 or worker194) and (pc!=expected or image[pc-32:pc-24]!=bytes.fromhex('0ab04be001005be3')
                        or image[pc-40:pc-36]!=bytes.fromhex('030050e1')):
        raise ValueError('unexpected external-music timing site')
    def word(a):return unpack_from('<I',image,a)[0]
    def ref(a):
        instruction=word(a)
        if instruction&0xfffff000!=0xe59f3000:raise ValueError('wrong time literal')
        return word(a+8+(instruction&4095))
    # Verify GetTickCount via its import slot, R0=GetTickCount()-start_tick,
    # both time scales and common error targets of all four bounds.
    branch=pc-56
    def dest(a):
        n=word(a)&0xffffff
        return a+8+4*(n-(1<<24) if n>>23 else n)
    stub=dest(branch)
    if (word(branch)>>24!=0xeb or image[stub:stub+12]!=bytes.fromhex('04c09fe500c09ce51cff2fe1') or
            not any(mod.dll.lower()==b'coredll.dll' and entry.ordinal==535 and
                    entry.address==word(stub+12) for mod in pe.DIRECTORY_ENTRY_IMPORT for entry in mod.imports)):
        raise ValueError('unexpected tick source')
    if (image[pc-52:pc-44]!=bytes.fromhex('083094e5030040e0') or
            ref(pc-44)!=120000 or ref(pc-20)!=86400 or
            image[pc+12:pc+20]!=_SECOND):
        raise ValueError('wrong sample conversion')
    edges=(pc-36,pc-24,pc+8,pc+20)
    if any(word(a)>>24!=0x8a for a in edges) or len({dest(a) for a in edges})!=1:
        raise ValueError('wrong bounds')
    return pc,image[pc-16:pc+24]


def observe(cpu,base,site,read,record):
    rva,pin=site
    pc=base+rva
    if pc&3 or (pc-16)>>12!=(pc+23)>>12:raise ValueError('unexpected code span')
    def at_comparison(c,addr,width,ctx):
        if width!=4 or addr!=pc or read(addr-16,len(pin))!=pin:return
        if len(record)>=8:raise ValueError('unexpected clock sample count')
        record.append([c.reg_read(UC_ARM_REG_R0),c.reg_read(UC_ARM_REG_R5)])
    cpu.hook_add(UC_HOOK_CODE,at_comparison,begin=pc,end=pc)
