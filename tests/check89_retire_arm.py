"""ARM consumer side of the PC-only VID23 lease. No CE or physical access."""
from hashlib import sha256
import gc
import json
import os
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from oasis_stream23_arm import (Machine, TRAILER, OUTPUT, DECODE, FREE, CLEANUP, ce,
                                packets, av, decoder, planar_bytes, BASE, UC_HOOK_CODE)
from build_ff10 import WORK


class Fault(Machine):
    """One producer write after initial validation or during token retirement."""
    injected = 0

    def DeviceIoControl(self, handle, cmd, *args):
        result=super().DeviceIoControl(handle,cmd,*args)
        if cmd==CLEANUP and self.which=='cleanup':
            assert result and not self.injected and self.decodes==self.nth
            assert not any(self.cpu.mem_read(TRAILER,64))
            self.injected=1
            self.put(TRAILER+(0 if self.nth==1 else 60),0x12345678)
        if cmd==DECODE and self.decodes==self.nth and self.which not in ('clean','next','stop','cleanup'):
            slot=TRAILER+32*((self.nth-1)%2)
            clear=self.which in ('clear','hold')
            ptr=(slot+(4 if self.which=='hold' else 0)) if clear else OUTPUT+384000
            def mutate(cpu,access,at,width,value,user):
                assert self.injected==0 and (not clear or (not value and not self.word(slot+20)))
                self.injected=1
                cpu.hook_del(hook)
                if self.which=='neighbor':
                    self.put(TRAILER+32*(self.nth%2)+20,0x12345678)
                else:
                    self.put(slot+20,0x12345678)
            hook=self.cpu.hook_add(UC_HOOK_MEM_WRITE if clear else UC_HOOK_MEM_READ,
                                   mutate,begin=ptr,end=ptr)
        return result


def case(build,key,nth,p,refs,baseline):
    q=Fault(build,'nonblack' if nth==1 else 'retry')
    q.which,q.nth,q.reject,q.gop,q.packets=key,nth,-1,4,p
    q.frames=[bytes([i+1,42])*384000 for i in range(len(p))]
    q.mount()
    step=q.table10['decoder_step']
    q.cpu.hook_add(UC_HOOK_CODE,q.capture_planes,begin=step,end=step)
    video=q.open_decoder()
    expected=key!='clean' and not baseline
    assert q.send(video,p[0])==1
    late=key in ('next','stop','cleanup')
    assert q.decodes==nth and q.injected==int(key!='clean' and not late)
    assert q.outputs==[refs[0] if expected and not late else q.frames[0]]
    if late and key!='cleanup':
        assert not any(q.cpu.mem_read(TRAILER,64))
        q.put(TRAILER+32*(nth%2)+20,0x12345678)
        if key=='next':
            assert q.send(video,p[1])==1 and q.outputs[1:]==refs[1:] and q.decodes==nth
    q.close(video)
    if key=='cleanup':
        assert q.injected==1 and q.commands().count(CLEANUP)==1
    if expected:
        assert FREE not in q.commands() and (CLEANUP in q.commands())==(key=='cleanup')
        assert len(q.buffers)==2 and q.claim_open and q.device_open
        witness=bytes(q.cpu.mem_read(TRAILER,64))
        assert b'\x78\x56\x34\x12' in witness
        if key=='hold':assert q.word(TRAILER+(nth-1)*32)==0x244c5345
        held=q.commands(),list(q.buffers),q.open_attempts
        q.mode='other-owner'
        reopened=q.open_decoder()
        assert reopened and q.play(reopened,p[:2])==refs[:2]
        q.close(reopened)
        assert held==(q.commands(),list(q.buffers),q.open_attempts)
        assert q.claim_open and q.device_open and q.cpu.mem_read(TRAILER,64)==witness
    else:
        assert q.commands()[-3:]==[CLEANUP,FREE,FREE]
        assert not q.device_open and not q.claim_open and not q.buffers
    assert q.run(q.entry,(BASE,0,0))==1 and not q.allocations and not q.loaded
    return dict(fault=key,slot=nth-1,retained=len(q.buffers),reopened_sw=expected,shown='DSP-fixture+SW' if key=='next' else 'SW' if expected and not late else 'DSP-fixture')


def run(tag,scope=None):
    if not __debug__ or tag not in ('lease89pre','lease89post','lease89return','lease89submit','lease89arena'):
        raise ValueError('PC reference and experimental build only')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    build=WORK/'astra89'/tag/'stream23/isolated-field-diagnostic-batch'
    abi=json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    assert build.resolve()==build and abi['vid1_stream23'] and not abi.get('device_build')
    p=list(packets(31,30,4))[:2]
    codec=decoder()
    refs=[planar_bytes(codec.decode(av.Packet(x))[0]) for x in p]
    rows=[]
    baseline=tag=='lease89pre'
    checks=['copy','neighbor','clear','hold','next','stop','clean']
    if scope is not None:
        if scope!='late' or tag!='lease89post':raise ValueError('use first protected build')
        checks=['cleanup']
        baseline=True
    elif tag in ('lease89return','lease89submit','lease89arena'):checks.append('cleanup')
    for key in (['copy'] if tag=='lease89pre' else checks):
        for nth in [1,2]:
            row=case(build,key,nth,p,refs,baseline)
            print(key,nth,row['shown'],flush=True)
            rows.append(row)
            gc.collect()
    print(json.dumps(dict(image=sha256((build/'i30usb.dll').read_bytes()).hexdigest(),rows=rows)))


if __name__=='__main__':run(*sys.argv[1:])
