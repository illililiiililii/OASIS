"""Count results inside our own PC46 Home procedure. Never change guest state."""
from collections import Counter
from hashlib import sha256
import json,sys
import pefile
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R
from gd13my_arm import translate
from observe_ce_dispatch import owner_token
from check89_renderer import Home46,CANDIDATE,EXPECTED
from check89_guest import main

# Fall-through points after each short-circuit check, generated PC46 only.
CHECKS={
    0x78b4:'request',0x7994:'shot',0x79dc:'split',0x7a00:'binding',
    0x7a14:'safe',0x7a20:'tpeg_clear',0x7b90:'geometry',
    0x7c00:'foreground',0x7c0c:'current',0x7c18:'renderer',
    0x7c2c:'gui',0x7c38:'process',0x7c48:'renderer_visible',
    0x7c58:'hidden',0x7c6c:'shot_bounds',0x7c8c:'zero_area',
    0x7cb0:'shot_origin',0x7cc4:'renderer_bounds',0x7cec:'full_area',
    0x7d08:'offset',0x7d10:'renderer_origin',0x7a48:'dispatch',0x7a5c:'reply'}


def classify(key,reg):
    if key=='offset':
        return 'other_y' if reg(2) else {0:'lcd',800:'sibling'}.get(reg(3),'other_x')
    if key=='reply':return {0:'refusal',62:'parked',63:'handled'}.get(reg(0),'other')
    if key=='shot':return {12:'map',24:'menu'}.get(reg(0),'other')
    return 'reached'


def sites():
    raw=CANDIDATE.read_bytes()
    if sha256(raw).hexdigest()!=EXPECTED:raise ValueError('PC46 only')
    pe=pefile.PE(data=raw,fast_load=True)
    section,=[s for s in pe.sections if s.Name.rstrip(b'\0')==b'.i30hom']
    assert pe.OPTIONAL_HEADER.ImageBase+section.VirtualAddress==0xc67000
    data=section.get_data()
    for offset,key in CHECKS.items():
        i=offset-0x7000
        assert 0<=i<=len(data)-12 and offset%4096<=4096-12
        yield 0xc60000+offset,key,data[i:i+12]


class Split(Home46):
    def route_begin(self):
        super().route_begin()
        self.reached=Counter()
        for addr,key,pin in sites():
            self.cpu.hook_add(UC_HOOK_CODE,self.count_site,(key,pin),begin=addr,end=addr)

    def count_site(self,cpu,address,width,ctx):
        if width!=4 or self.phase not in ('park','return'):return
        key,pin=ctx
        page=translate(cpu,address)
        if not page or not page.physical or not self.contains_ram(page.physical,len(pin)):return
        if cpu.mem_read(page.physical,len(pin))!=pin or owner_token(cpu) is None:return
        result=classify(key,lambda i:cpu.reg_read(R+i))
        self.reached[self.phase,key,result]+=1

    def route_end(self):
        r=super().route_end()
        record=dict(physical=False,trial=EXPECTED,tick=self.clock_ticks(),failure=self.stop_reason,
                    counts=[[*k,n] for k,n in self.reached.items()])
        with (self.output.parent/'split89.json').open('x') as f:json.dump(record,f,indent=2)
        return r


if __name__=='__main__':
    name,=sys.argv[1:]
    if not __debug__ or not name.startswith('mtls89renderSplit') or not name.isalnum():
        raise ValueError('use a new PC46 observation')
    main(name,'retire','pending',guest=Split,home=True,renderer=True)
