"""Passive .061 guest probe. No VID emulation or replacement of CE results."""
from hashlib import sha256
from pathlib import Path
from struct import unpack
import json

import pefile
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP

from gd13my_arm import translate
from gd13my_guest_vid1 import GuestRam, executable_aliases

ROOT = Path('D:/gd13my-h264-neon/build/ti-codec-static/rom')
MODULES = {
    'videodev.dll': ('8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf',
                     0x9cd0, 0xa42c, {
                         0x9cd0:'io', 0x9e18:'start', 0x9e1c:'init-result',
                         0xaff8:'slot', 0xaffc:'cap-result', 0xb01c:'format-result',
                         0xb0a0:'query-result', 0xb0b8:'pool-result', 0xb114:'bind-result',
                         0xb164:'codec-result', 0xa6ac:'handle', 0xa70c:'submit',
                         0xa710:'transport-result', 0xa23c:'exit'}),
    'dsp_bridge.dll': ('4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae',
                      0x255ba4, 0x25590c, {
                          0x255ba4:'io', 0x25590c:'transaction', 0x255994:'reset-check',
                          0x256304:'mapping', 0x25634c:'queue-result', 0x2559d8:'posted',
                          0x255a24:'wait', 0x255a28:'wait-result', 0x255a40:'receive-result',
                          0x255a6c:'transaction-result'}),
}


def images():
    for name,(digest,anchor,confirm,sites) in MODULES.items():
        raw=(ROOT/name).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError('Unexpected local driver '+name)
        with pefile.PE(data=raw) as pe:
            code=pe.get_memory_mapped_image()
        for rva in (anchor,confirm):
            signature=code[rva:rva+32]
            if len(signature)!=32 or code.count(signature)!=1:
                raise ValueError('Ambiguous driver signature')
        yield name,code


def instrument(base):
    class Observe(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            if self.guest_vid1 is not None:
                raise ValueError('Host VID emulation invalidates observation')
            self.dsp15_missing=dict(images())
            self.dsp15_aliases={}
            self.dsp15_count=0
            self.dsp15_scans=0
            self.dsp15_next=0
            self.dsp15_log('probe')

        def dsp15_log(self,event,**extra):
            if self.dsp15_count>=1024:
                return
            row=dict(ticks=self.clock_ticks(),event=event,**extra)
            if self.dsp15_count==1023:
                row=dict(event='truncated')
            with Path(self.output).with_suffix('.dsp15.jsonl').open(
                    'a' if self.dsp15_count else 'x',encoding='ascii') as stream:
                print(json.dumps(row),file=stream)
            self.dsp15_count+=1

        def dsp15_bind(self,name,code,origin):
            sites=MODULES[name][3]
            aliases=self.dsp15_aliases.setdefault(name,[])
            if origin in aliases:
                return
            index=len(aliases)
            aliases.append(origin)
            def callback(cpu,address,size,_):
                rva=address-origin
                if size!=4 or self.dsp15_count>=1024:
                    return
                def reg(i):
                    return cpu.reg_read(UC_ARM_REG_R0+i)
                def words(at):
                    return unpack('<III',GuestRam(self,at,12).read())
                try:
                    event=sites[rva]
                    if GuestRam(self,address,8).read()!=code[rva:rva+8]:
                        self.dsp15_log('unmatched',module=name,rva=hex(rva))
                        return
                    extra={}
                    if event=='io':
                        extra=dict(op=hex(reg(1)),size=reg(3))
                    elif event=='submit':
                        out=words(cpu.reg_read(UC_ARM_REG_SP))[0]
                        tx,n,slot=words(reg(2))
                        _,m,other=words(out)
                        cmd=int.from_bytes(GuestRam(self,tx,2).read(),'little')
                        extra=dict(cmd=hex(cmd),tx=n,rx=m,slot=slot,rx_slot=other)
                        # A mapped code alias need not own the active data section.
                        # Only sample the null/non-null state, never an address.
                        states=[]
                        for address_base in self.dsp15_aliases.get('dsp_bridge.dll',[]):
                            try:
                                word=GuestRam(self,address_base+0x25a290,4).read()
                                states.append('set' if any(word) else 'null')
                            except (ValueError,UcError):
                                states.append('unreadable')
                        extra['shared_by_alias']=states
                    elif event.endswith('-result') or event=='posted':
                        extra=dict(result=hex(reg(0)))
                    elif event=='handle':
                        extra=dict(invalid=reg(0)==0xffffffff)
                    elif event=='mapping':
                        extra=dict(missing=not reg(3))
                    elif event=='wait':
                        extra=dict(timeout=reg(3))
                    elif event=='exit':
                        extra=dict(ok=bool(reg(6)))
                    self.dsp15_log(event,module=name,rva=hex(rva),alias=index,**extra)
                except (UcError,ValueError):
                    self.dsp15_log('unreadable',module=name,rva=hex(rva))
            for rva in sites:
                self.cpu.hook_add(UC_HOOK_CODE,callback,begin=origin+rva,end=origin+rva)
            self.dsp15_log('bound',module=name,alias=index)

        def dsp15_scan(self):
            self.dsp15_scans+=1
            self.dsp15_log('scan',index=self.dsp15_scans)
            cpu=self.cpu
            added=False
            for start,length in self.ram:
                for off in range(0,length,1<<20):
                    data=cpu.mem_read(start+off,min(1<<20,length-off))
                    for name,code in list(self.dsp15_missing.items()):
                        _,anchor,confirm,_=MODULES[name]
                        signature=code[anchor:anchor+32]
                        at=data.find(signature)
                        while at>=0:
                            for va in executable_aliases(self,start+off+at):
                                origin=va-anchor
                                if origin<0 or origin&4095:
                                    continue
                                other=translate(cpu,origin+confirm)
                                if (other and other.physical is not None and
                                        self.contains_ram(other.physical,32) and
                                        cpu.mem_read(other.physical,32)==code[confirm:confirm+32]):
                                    self.dsp15_bind(name,code,origin)
                                    added=True
                            at=data.find(signature,at+1)
            if added:
                for name in self.dsp15_aliases:
                    self.dsp15_missing.pop(name,None)
                self.cpu.ctl_flush_tb()

        def poll_devices(self,cpu):
            if (self.clock_units>=self.next_poll_units and self.dsp15_missing and
                    self.dsp15_scans<8 and self.clock_ticks()>=self.dsp15_next):
                ticks=self.clock_ticks()
                self.dsp15_next=ticks+8*32768
                if b'DSP Version FAILED' in self.uart.output or ticks>=350*32768:
                    self.dsp15_scan()
                    self.dsp15_next=ticks+26*32768
            super().poll_devices(cpu)
    return Observe
