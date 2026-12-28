"""Passive map-HOME eligibility observations, genuine PC44 in-memory .061 only."""
from collections import Counter
import json,sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R
from observe_ce_dispatch import owner_token
from gd13my_arm import translate
from check89_navikey import Navi,main,PARK,v

NAV='/application/navi/gddnavi.exe'
PIN='fd13525894f2c6260b76c6472f2b0a1a2fed0398cfc76c06931364fd5866cd61'
# All probes are at results, not branches or replacement calls. The context is
# the .061 NAV executable plus the exact PC44 .i30hom text.
SITES={
    0xc6f600:('foreground','000055e30300001a0040a0e3'),
    0xc6f648:('tpeg','006050e2edffff1a31e0ffeb'),
    0xc6f654:('stock_safe','004050e2eaffff0a0610a0e1'),
    0xc6f668:('projection','000050e3e6ffff0a0620a0e1'),
    0xc6f680:('park_reply','3e0050e3e0ffff0abbdeffeb'),
    0xc6f60c:('allowed','0400a0e17040bde81eff2fe1'),
    0xc6fa40:('key','62dfffeb3f3040e2000073e2'),
    0xc6fa44:('handled','3f3040e2000073e20300a0e0'),
    0xc67964:('route','0720a0e10630a0e10500a0e1'),
    0xc67824:('reply','0700a0e114d08de2f04fbde8'),
    # PC44 for_target79. Do not store window handles or synthesize a reply.
    0xc677f0:('lookup','000058e3080050110130a013'),
    0xc67840:('current','000050e30300001a020057e3'),
    0xc67848:('thread_rejected','020057e3f3ffff1a2c029fe5'),
    0xc67860:('gui','004050e2f7ffff0a0d10a0e1'),
    0xc67874:('same_gui','040050e1f2ffff1a00309de5'),
    0xc6788c:('same_pid','020053e1ecffff1a0410a0e3'),
    0xc678a0:('has_owner','0060a0e134feffeb022047e2'),
    0xc678a8:('shot','022047e2009072e20290a9e0'),
    0xc6791c:('target','0b0056e100005b133100001a'),
    0xc6792c:('link_safe','000050e354019f052e00000a'),
    0xc6793c:('link_tpeg','000050e32e00001a01b024e2'),
    0xc67978:('receiver','3f0050e30040a01301400402')}


def classify(name,r):
    if name=='foreground':
        map_window,foreground=r(5),r(0)
        return 'no-map' if not map_window else 'vacant' if not foreground else (
            'map' if map_window==foreground else 'other')
    if name=='key':return 'sent'
    if name=='lookup':return 'missing' if not r(0) else 'changed' if r(8) and r(8)!=r(0) else 'found'
    if name=='thread_rejected':return r(7)
    if name=='same_gui':return int(r(0)==r(4))
    if name=='same_pid':return int(r(3)==r(2))
    if name=='shot':return r(0)
    if name=='target':return 'key' if not r(11) else 'map' if r(11)==r(6) else 'other'
    if name=='receiver':return r(0)
    if name=='allowed':return int(bool(r(4)))
    if name in ('reply','route'):return r(7)
    if name in ('handled','park_reply'):return r(0)
    return int(bool(r(0)))


PC44_MAP='b38d9aca52b2d15eff2ddb8f4755a11f1e9a4b0a333f05bfc4f768665687bc58'


def unconnected():
    """Pin both maps of the unconnected .061 PC44 trial, not an AA image."""
    from check89_navikey import DOC,HEADER,MAP,sha256,Image
    root=DOC/'oasis89'
    path=root/'map89-independent.png'
    record=json.loads((root/'map89-alone.json').read_bytes())
    assert not any(record[k] for k in ('active_phone','first_frame','physical','fail'))
    assert record['tag']=='alone89map1' and record['reference']==MAP
    assert record['repeated'] and record['stop']=='guest_stopped' and record['phase']=='end'
    assert [i['tap'] for i in record['operator']]==[[200,438],[142,34],[200,438],None]
    assert [i['state'] for i in record['operator']]==['home1','map1','home2','map2']
    assert path.resolve()==path and sha256(path.read_bytes()).hexdigest()==PC44_MAP
    with Image.open(path) as png:
        assert png.size==(800,480)
        result=png.convert('RGB')
    assert sha256(HEADER+result.tobytes()).hexdigest()==record['operator'][1]['frame']==record['operator'][3]['frame']
    return result


class Observed(Navi):
    def route_begin(self):
        super().route_begin()
        self.baseline88=self.full
        self.full=unconnected()
        self.observe_owners()

    def observe_owners(self):
        self.changes=[]
        self.disp=Counter()
        self.last_values={}
        self.first_park=None
        self.stop_reason=None
        for pc,(key,pin) in SITES.items():
            self.cpu.hook_add(UC_HOOK_CODE,self.check,(key,bytes.fromhex(pin)),begin=pc,end=pc)

    def check(self,cpu,address,width,ctx):
        key,pin=ctx
        if width!=4 or SITES[address][0]!=key:return
        page=translate(cpu,address)
        if not page or not page.physical or not self.contains_ram(page.physical,len(pin)):return
        if cpu.mem_read(page.physical,len(pin))!=pin:return
        tid=owner_token(cpu)
        if tid is None:return
        phase='parked' if self.phase=='park' and (self.first_park is not None or PARK in self.uart.output) else self.phase
        value=classify(key,lambda i:cpu.reg_read(R+i))
        self.disp[(phase,key,value)]+=1
        tag=phase,key,tid
        if self.last_values.get(tag)!=value:
            if len(self.changes)>=512:raise RuntimeError('unstable map eligibility')
            self.changes.append([self.clock_ticks(),phase,key,value,tid])
            self.last_values[tag]=value
            if phase in ('park','parked','return'):print('eligibility89',*self.changes[-1],flush=True)

    def inspect_projection(self):
        super().inspect_projection()
        if self.phase!='park' or (self.first_park is None and PARK not in self.uart.output):return
        now=self.clock_ticks()
        if self.first_park is None:self.first_park=now
        # Fail-only capture boundary. No additional key, no guest deadline
        # modification, no forced focus change and no successful result here.
        if now-self.first_park>=8*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='no-confirmed-map-within-8s'
            self.closing.set()

    def route_end(self):
        result=super().route_end()
        comparisons=None
        if self.last_map:
            from check89_navikey import distinct,screen
            frame=screen(self.last_map)
            comparisons=dict(pinned=PC44_MAP,previous=distinct(frame,self.baseline88),
                             installed=distinct(frame,self.full))
        evidence=dict(physical=False,scope='PC44',tick=self.clock_ticks(),comparisons=comparisons,
            changes=self.changes,observations=[[*k,n] for k,n in sorted(self.disp.items())],
            failed=self.stop_reason,route=result)
        with (self.output.parent/'owners89.json').open('x') as stream:
            json.dump(evidence,stream,indent=2)
        return result


if __name__=='__main__':
    from check89_live import chain
    name,probe=sys.argv[1:]
    if not __debug__ or not name.startswith('mtls89map') or not name.isalnum() or probe not in ('stages','pending'):
        raise ValueError('dedicated CE observation only')
    _,image=chain('enhanced')
    if image[NAV].hex()!=PIN:raise ValueError('wrong PC44 image')
    main(name,'retire',probe,guest=Observed,home=True)
