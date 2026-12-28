"""Inject broken .061 VID_ALLOC replies in user-mode Unicorn. No device or DSP."""
from check89_submit_arm import (Machine,INPUT,OUTPUT,INIT,FREE,ce,packets,
    av,decoder,planar_bytes,BASE,UC_HOOK_CODE,UC_HOOK_MEM_WRITE,sha256,gc,json,os,Path,sys,WORK)
from oasis_stream23_arm import ALLOC
from oasis_surface import START,LIMIT,PIXELS,CAPACITY

CASES={
    'input-va-byte':(0,0,INPUT+1),
    'input-pa-word':(0,4,START+0x100000+4),
    'input-before':(0,4,START-4096),
    'input-end':(0,4,LIMIT-CAPACITY+4096),
    'input-short':(0,8,CAPACITY-1),
    'output-va-byte':(1,0,OUTPUT+1),
    'output-va-word':(1,0,OUTPUT+4),
    'output-pa-word':(1,4,START+0x300000+4),
    'output-before':(1,4,START-4096),
    'output-tail':(1,4,LIMIT-((PIXELS+4095)&~4095)),
    'output-end':(1,4,LIMIT),
    'output-length':(1,8,LIMIT-START-0x300000+1),
    'output-short':(1,8,PIXELS+4095),
}


class Allocation(Machine):
    def DeviceIoControl(self,h,cmd,req,*args):
        if cmd==INIT:
            # Stop at first downstream contact. No synthetic DECODE success.
            self.events.append(cmd)
            return 0
        if cmd!=ALLOC:return super().DeviceIoControl(h,cmd,req,*args)
        i=len(self.buffers)
        assert super().DeviceIoControl(h,cmd,req,*args)
        # Leave space around both mappings. Otherwise an input offset
        # of +4 aliases the output and exercises the old overlap guard.
        self.put(req+4,START+(1+2*i)*0x100000)
        if i==self.case[0]:
            self.put(req+self.case[1],self.case[2])
            self.fired=True
        return 1


def trial(path,kind,p,refs,base):
    q=Allocation(path,'nonblack')
    q.case,q.fired=CASES[kind],False
    q.reject,q.gop,q.packets=-1,4,p
    q.mount()
    step=q.table10['decoder_step']
    q.cpu.hook_add(UC_HOOK_CODE,q.capture_planes,begin=step,end=step)
    writes=[]
    def write(cpu,access,at,width,value,user):
        writes.append((at,width))
    q.cpu.hook_add(UC_HOOK_MEM_WRITE,write,begin=INPUT,end=OUTPUT+PIXELS+4095)
    video=q.open_decoder()
    assert q.send(video,p[0])==1 and q.outputs==refs[:1] and q.fired
    q.close(video)
    init=q.commands().count(INIT)
    if base:
        assert init==int(not kind.endswith('short'))
        assert sum(n for a,n in writes)==64*init
        if not init:
            assert q.commands()==[ALLOC]*(q.case[0]+1)+[FREE]*(q.case[0]+1)
    else:
        assert not writes and not init and not q.decodes
        assert q.commands()==[ALLOC]*(q.case[0]+1)
        assert q.device_open and q.claim_open and len(q.buffers)==q.case[0]+1
        held=q.commands(),list(q.buffers),q.open_attempts
        q.mode='other-owner'
        reopened=q.open_decoder()
        assert reopened and q.play(reopened,p)==refs
        q.close(reopened)
        assert not writes and held==(q.commands(),list(q.buffers),q.open_attempts)
    assert q.run(q.entry,(BASE,0,0))==1 and not q.allocations and not q.loaded
    return dict(case=kind,initialization=init,pre_init_bytes=sum(n for a,n in writes),
                freed=q.commands().count(FREE),retained=len(q.buffers),sw_current=True,
                sw_reopen=not base)


def run(tag):
    if not __debug__ or tag not in ('lease89submit','lease89arena'):
        raise ValueError('isolated PC stream23 only')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    path=WORK/'astra89'/tag/'stream23/isolated-field-diagnostic-batch'
    abi=json.loads((path/'abi.json').read_bytes())['i30usb.dll']
    assert path.resolve()==path and abi['vid1_stream23'] and not abi.get('device_build')
    p=list(packets(31,30,4))[:2]
    codec=decoder()
    refs=[planar_bytes(codec.decode(av.Packet(x))[0]) for x in p]
    rows=[]
    for k in CASES:
        row=trial(path,k,p,refs,tag=='lease89submit')
        print(row,flush=True)
        rows.append(row)
        gc.collect()
    print(json.dumps(dict(image=sha256((path/'i30usb.dll').read_bytes()).hexdigest(),rows=rows)))


if __name__=='__main__':run(*sys.argv[1:])
