"""Execute the stock panel size query and the immediately following DDI width change."""
import json
from hashlib import sha256
from struct import unpack
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R5
from verify_gd13my_dsp_mapping import inspect_rom, module_details, run
from oasis54_home import ROM, lab, PINS
from gd13my_display import LcdDisplay


def audit():
    if not __debug__:
        raise ValueError('assertions required')
    kernel=ROM.read_bytes()
    assert sha256(kernel).hexdigest()==PINS[ROM]
    rom,read=inspect_rom(kernel,include_reader=True)
    row,=[r for r in rom['contents'] if r['name'].lower()=='ddi.dll']
    sec=module_details(row,read)['sections'][0]
    va=int(sec['runtime_va'],16)
    code=read(int(sec['stored_va'],16),sec['stored_bytes'])[0]
    uc=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    uc.mem_map(va,(len(code)+4095)&~4095)
    uc.mem_write(va,code)
    obj=0x20000000
    uc.mem_map(obj,65536)
    uc.reg_write(UC_ARM_REG_R5,obj)
    def dims():
        return unpack('<III',uc.mem_read(obj+0x2c,12))
    run(uc,0xc08ef478,0xc08ef488)
    first=dims()
    assert first==(6,800,480)
    run(uc,0xc08ef488,0xc08ef498)
    second=dims()
    assert second==(6,1600,480)
    return dict(kernel=PINS[ROM],module='ddi.dll',panel_query=first,ddi_object=second)


def view(tag):
    if not tag.startswith('stock86v87') or not tag.isascii() or not tag.isalnum():
        raise ValueError('expected PC trace tag')
    trace=(lab.WORK/'astra62'/tag/'system.jsonl').read_bytes()
    planes=[a for t,k,a in map(json.loads,trace.splitlines()) if k=='plane' and a and a[3]&1]
    assert planes
    mapped=[]
    for regs in planes:
        box,status=LcdDisplay.layout(regs,lambda addr,size:0x84000000<=addr<addr+size<=0x84177000)
        assert status=='captured' and box[1:4]==(800,480,3200)
        if box not in mapped:
            mapped.append(box)
    return dict(sha256=sha256(trace).hexdigest(),enabled_transitions=len(planes),
                observed=mapped,virtual_only=True,physical_geometry='unknown')


if __name__=='__main__':
    import sys
    result=audit()
    if len(sys.argv)>1:
        result.update(view(sys.argv[1]))
    print(json.dumps(result,indent=2))
