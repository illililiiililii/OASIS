"""Read-only timestamps on .061 XIP clock setters in a fresh virtual guest."""
from datetime import datetime, timezone
import struct
import sys
import time
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R4
from gd13my_arm import translate
from phase1_rom import inspect_rom,module_details
import oasis87_panel as panel

NAMES={'SetTimeZoneBias','SetTimeZoneInformation','SetSystemTime','SetLocalTime'}


def hooks(guest):
    rom,read=inspect_rom(guest.image,include_reader=True)
    alias=int(rom['address_alias_delta'],16)
    registered=set()
    pending={}

    def capture(cpu,address,_size,expected):
        file,name,pa=expected
        fetch=translate(cpu,address)
        if not fetch or fetch.physical!=pa:
            return
        r0=cpu.reg_read(UC_ARM_REG_R0)
        caller=cpu.reg_read(UC_ARM_REG_LR)
        if name=='SetTimeZoneBias':
            params=struct.unpack('<2i',struct.pack('<2I',r0,cpu.reg_read(UC_ARM_REG_R1)))
        else:
            fmt='<i' if name=='SetTimeZoneInformation' else '<8H'
            n=struct.calcsize(fmt)
            ptr=translate(cpu,r0)
            if not r0 or r0&1 or (r0&4095)+n>4096 or not ptr or ptr.physical is None or not guest.contains_ram(ptr.physical,n):
                params=None
            else:
                params=struct.unpack(fmt,cpu.mem_read(ptr.physical,n))
        stamp=datetime.fromtimestamp(guest.eps.now()+guest.eps.offset,timezone.utc)
        guest.log87('setter',[file,name,hex(caller),params,stamp.isoformat(timespec='seconds')])
        if caller in (0x17aec,0x413813b4,0x89318):
            site=translate(cpu,caller)
            if site and site.physical is not None:
                pending[caller]=(name,site.physical)
        if name=='SetTimeZoneInformation' and caller==0x413813b4:
            base=cpu.reg_read(UC_ARM_REG_R4)+0x50
            ptr=translate(cpu,base)
            if not (base&3 or (base&4095)>4096-20 or not ptr or ptr.physical is None
                    or not guest.contains_ram(ptr.physical,20)):
                obj=struct.unpack('<5i',cpu.mem_read(ptr.physical,20))
                guest.log87('zone',[obj[0],obj[1],obj[2],obj[4]])
        if name=='SetTimeZoneInformation':
            # Don't export uninitialised stack bytes or timezone names.
            valid=[]
            for off in (0x44,0x98):
                field=translate(cpu,r0+off)
                if field and field.physical is not None and guest.contains_ram(field.physical,16):
                    y,m,dow,day,h,i,s,ms=struct.unpack('<8H',cpu.mem_read(field.physical,16))
                    valid.append('disabled' if not m else 'relative' if (
                        not y and 1<=m<=12 and dow<7 and 1<=day<=5 and h<24 and i<60 and s<60 and ms<1000
                    ) else 'other')
            guest.log87('transitions',[hex(caller),valid])

    for row in rom['contents']:
        if row['name'] not in ('coredll.dll','k.coredll.dll'):
            continue
        module=module_details(row,read)
        for exp in module['exports']:
            name=exp['name']
            if name not in NAMES:
                continue
            rva=int(exp['rva'],16)&~1
            for section in module['sections']:
                offset=rva-int(section['rva'],16)
                flags=int(section['flags'],16)
                if 0<=offset<min(section['size'],section['stored_bytes']) and flags&0x20000000 and not flags&0x2000:
                    va=int(section['runtime_va'],16)+offset
                    physical=int(section['stored_va'],16)-alias+offset
                    guest.cpu.hook_add(UC_HOOK_CODE,capture,(row['name'],name,physical),begin=va,end=va)
                    if row['name']=='coredll.dll' and name=='SetTimeZoneInformation':
                        assert rva==0x21408
                        def branch(cpu,address,_size,ctx):
                            pa,point=ctx
                            match=translate(cpu,address)
                            if match and match.physical==pa:
                                guest.log87('tzpath',hex(point))
                        for point in (0x21458,0x214a8,0x214c0,0x214d4):
                            where=va+point-rva
                            guest.cpu.hook_add(UC_HOOK_CODE,branch,(physical+point-rva,point),
                                               begin=where,end=where)
                    registered.add((row['name'],name))
                    break
    if len(registered)!=8:
        raise ValueError('missing .061 ROM exports')
    guest.log87('watch',sorted(registered))
    def returned(cpu,address,_size,_data):
        info=pending.get(address)
        if info:
            fetch=translate(cpu,address)
            if fetch and fetch.physical==info[1]:
                guest.log87('returned',[info[0],hex(address),cpu.reg_read(UC_ARM_REG_R0)])
                del pending[address]
    for site in (0x17aec,0x413813b4,0x89318):
        guest.cpu.hook_add(UC_HOOK_CODE,returned,None,begin=site,end=site)


class Clock(panel.Observe):
    check_shell=False
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        hooks(self)
        self.start=time.monotonic()

    def operator_input(self):
        if self.clock_ticks()>=(23500000 if self.check_shell else 18800000):
            if not self.consent or (self.check_shell and not self.shell) or (
                    not self.check_shell and (not self.navigation_ready or self.shell)):
                raise ValueError('stock navigation unavailable')
            self.log87('elapsed',round(time.monotonic()-self.start,3))
            self.save('clock87')
            self.closing.set()
        super().operator_input()


if __name__=='__main__':
    with patch.object(panel,'Observe',Clock):
        tag,seed=sys.argv[1:]
        if seed not in ('baseline','closed','shell'):
            raise ValueError('unknown virtual profile')
        Clock.check_shell=seed=='shell'
        panel.run(tag,clock=True,return_only=not Clock.check_shell,after_shell=seed=='closed')
