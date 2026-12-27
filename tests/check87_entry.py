"""Cross-check stock .061 shell observations, clock and display against local guest data only."""
from pathlib import Path
from hashlib import sha256
import json
import re
from struct import unpack_from
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SP
from check86_guest import reopen
from check87_ddi import audit,view
from oasis53_arm import stock
from oasis54_home import lab
from oasis86_visit import clock,assess
from oasis87_panel import SEED,PIN

ROOT=lab.WORK/'astra62'
HERE=lab.WORK/'astra87'


def dispatch():
    raw=next(v for k,v in stock().items() if k.lower()=='ucomh_new.exe')
    assert sha256(raw).hexdigest()=='be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029'
    pe=pefile.PE(data=raw,fast_load=True)
    base=pe.OPTIONAL_HEADER.ImageBase
    data=pe.get_memory_mapped_image()
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(base,(len(data)+4095)&~4095)
    cpu.mem_write(base,data)
    cpu.mem_map(0x100000,4096)
    cpu.reg_write(UC_ARM_REG_SP,0x100800)
    cpu.emu_start(0x3a094,0x3a0cc,count=14)
    handlers={}
    for index,op in enumerate((0x11,0x12)):
        key,_,handler=unpack_from('<3I',cpu.mem_read(0x44408+24*index,12))
        assert key==op and handler==(0x1e7e8,0x1e8e8)[index],(key,hex(handler))
        handlers[hex(key)]=hex(handler)
    assert unpack_from('<4I',data,0x172f0-base)==(0xe3a03000,0xe3a0200c,0xe3a010e0,0xe1a00005)
    return handlers


def shell():
    a=ROOT/'stock86v87a'
    raw=(a/'monitor.bin').read_bytes()
    u=raw.split(b'Can create explorer')
    assert len(u)==2 and b'SysMag-' not in u[1]
    trace=(HERE/'shell.log').read_text(encoding='utf-16' if (HERE/'shell.log').read_bytes().startswith(b'\xff\xfe') else 'utf-8')
    commands=re.findall(r'^operator (\d+) (.*)$',trace,re.M)
    assert [cmd for _,cmd in commands[-4:]]==["['tap', '32', '226']","['radio']","['position']","['end']"]
    images=[lab.file_hash(a/(key+'.png')) for key in ('mydevice','closeitem','closed','afterfm','afterpos')]
    assert len(set(images[:3]))==3 and len(set(images[2:]))==1
    return dict(close_fm_position_end=[int(t) for t,_ in commands[-4:]],after=images[2],serial_after_launch=len(u[1]),
                manager_tags_after_launch=0,physical_recovery=False)


def eps():
    tag='stock86v87eps'
    path=ROOT/tag
    assert lab.file_hash(ROOT/SEED/'cow.bin')==PIN
    first=reopen(path)
    assert first==reopen(path)
    name,raw,out=first
    for p in ('A','B'):
        assert (HERE/'replay'/p/name).read_bytes()==raw
    decision=assess(HERE/'replay','install-pre')
    assert decision['decision']=='STOP' and decision['blockers']==['screen_unconfirmed']
    t0,t1=clock(raw)
    assert t0.year==2026 and t1>t0
    assert raw.count(b'bias_minutes=540 ')==2
    serial=(path/'monitor.bin').read_bytes()
    assert b'[DrFish] Set OS Time (from RTC)' in serial
    assert b'Request to stop system watch dog reset to uCom' in serial
    uart=[json.loads(s) for s in (path/'system.jsonl').read_bytes().splitlines()]
    requests=[(t,d) for t,k,d in uart if k=='CE']
    assert requests[-1][1]=='e0010c' and uart[-1][1]=='rtc'
    out.update(view(tag))
    out.update(admission=decision['decision'],flags=decision['blockers'],gate=decision['verified'],
               end_request=requests[-1],rtc_activity=uart[-1][2],bias=540,start_utc=t0.isoformat(),end_utc=t1.isoformat(),
               independent_clock_confirmed=False)
    return out


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    print(json.dumps(dict(dispatch=dispatch(),window=shell(),ddi=audit(),virtual_gate=eps()),indent=2))
