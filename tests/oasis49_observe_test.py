"""Execute the actual pinned projection header decode in isolated Unicorn RAM."""
from hashlib import sha256
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R6,UC_ARM_REG_SP
from oasis47_phone import selection
from oasis49_observe import Monitor, CLOCK_LR
from oasis42_metrics import pcm_run


def check(profile):
    _,driver,_,pins=selection(['--samsung',profile])
    data=driver.read_bytes()
    assert sha256(data).hexdigest()==pins[driver]
    with pefile.PE(data=data,fast_load=True) as pe:
        image=pe.get_memory_mapped_image()
    base=0x100000
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(base,0x100000)
    cpu.mem_write(base,image)
    mon=Monitor(profile)
    mon.install(cpu,base+CLOCK_LR,lambda a,n:bytes(n))
    assert not mon.bound
    mon.install(cpu,base+CLOCK_LR,cpu.mem_read)
    mon.install(cpu,base+CLOCK_LR,cpu.mem_read)
    assert mon.bound
    stack=base+0xf0000
    cpu.reg_write(UC_ARM_REG_SP,stack)
    cpu.mem_write(stack+0x24,(stack+256).to_bytes(4,'little'))
    hook=base+mon.sites[0]
    lines=[]
    mon.clock=lambda: tick
    tick=0
    mon.mark_loss()
    for n,(channel,code,size) in enumerate([(4,0,8202)]*405+[(6,0,650),(0,18,4),(3,0,151),
                                                (4,0,8202),(4,0x8002,2),(4,0,8202)]):
        tick=n*64
        if n==300:mon.mark_loss()
        cpu.mem_write(stack+0x1c,channel.to_bytes(4,'little'))
        cpu.mem_write(stack+256,code.to_bytes(2,'big'))
        cpu.reg_write(UC_ARM_REG_R6,size)
        cpu.emu_start(hook-48,hook+4,count=13)
        lines.append(f'rxmeta {n} {channel} {code} {size} {float(n)} 0')
    assert mon.stats['peak_8192_run']==pcm_run(lines)['packets']==405 and mon.run==1
    assert mon.stats['music_data']==407 and mon.stats['music_stop']==1
    assert mon.stats['focus_requests']==mon.stats['guide_data']==mon.stats['video_data']==1
    window,=mon.report()['recent']
    assert window['end']=='stop' and window['guest_ticks']==(405+3+1)*64
    assert window['music_packets']==406 and window['music_bytes']==406*8192
    assert window['host_ms']>=0 and mon.report()['pending'] is None
    for _ in range(10):
        mon.mark_loss()
        assert mon.report()['pending']['end']=='open'
        mon.record(4,0x8001,6)
    assert len(mon.windows)==8 and all(row['end']=='restart' for row in mon.windows)
    print(profile,dict(mon.stats),pcm_run(lines))


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    for key in ('--dev48','--dev49'):check(key)
