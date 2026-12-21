"""PC harness smoke test. No physical device discovery or guest boot."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from gd13my_mmio import OmapSdMa
from oasis49_live import Controls, phone
from oasis49_observe import Monitor, attach_playback


def channel():
    source=0x81770000
    data=b'\x42\x12'*1764
    dma=OmapSdMa(None,0,(lambda p,n:source<=p<=source+len(data)-n,
                         lambda p,n:data[p-source:p-source+n],None))
    dma.write(0x18,4,1)
    for offset,value in ((8,14),(16,2),(20,882),(24,1),(28,source),
                         (32,dma.MCBSP_TX),(0,0x0400105f|dma.ENABLE)):
        dma.write(dma.CHANNEL+offset,4,value)
    return dma


def check(tmp):
    harness=Controls(tmp/'controls')
    rear=[]
    tick=0
    m=SimpleNamespace(image=phone.ROM.read_bytes(),cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM),
                      monitor=Monitor('--dev48'),first=True,clock_ticks=lambda:tick,
                      micom=SimpleNamespace(report_rear_view=rear.append),dma=channel(),
                      report_media=lambda:None)
    for n in (0,328,656,1312):
        m.dma.service_playback(n)
    assert not m.dma.playback_transfers and not m.dma.playback_halves
    attach_playback(m,phone.v.GUEST_TICKS_PER_SECOND)
    assert m.dma.playback_clock==(32768,44100)
    for n in (0,328,656,1312):
        m.dma.service_playback(n)
    assert m.dma.playback_transfers==m.dma.playback_halves==1
    stats=m.monitor.stats
    assert stats['dma_nonzero_block_bytes_'+str(m.dma.MCBSP_TX)]==3528
    def arm(cmd='arm'):
        harness.last=0
        (harness.path/'input').write_text(cmd)
        harness.poll(m)
    arm()
    stats['music_data']+=2
    harness.poll(m)
    assert not rear
    m.wave_counter.sink.push(1,b'\0\0')
    harness.poll(m)
    assert not rear
    m.wave_counter.sink.push(1,b'\0\1')
    harness.poll(m)
    assert rear==[True]
    tick=3*32768-1
    harness.poll(m)
    assert rear==[True]
    tick+=1
    harness.poll(m)
    assert rear==[True,False]
    arm()
    stats.update(music_data=2,wave_nonzero=1,loss_attempt=1)
    harness.poll(m)
    assert rear==[True,False] and harness.armed is None
    for bad in ('arm -1','arm bad','arm 4','arm 4097','arm 99999','arm 9 extra'):
        arm(bad)
        assert harness.armed is None
    for key in ('music_stop','music_ack_failed','pcm_error','peer_goodbye'):
        arm('arm 430')
        assert harness.armed
        stats[key]+=1
        harness.poll(m)
        assert harness.armed is None and rear==[True,False]
        stats[key]=0
    arm('arm 430')
    stats.update(music_data=426,wave_nonzero=1,music_ack_sent=429)
    harness.poll(m)
    assert rear==[True,False]
    stats['music_ack_sent']+=1
    harness.poll(m)
    harness.poll(m)
    assert rear==[True,False,True] and harness.armed is None
    print('unclocked 0/0, clocked 1/1, nonzero bytes 3528, clear and cancellation OK')


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory() as tmp:check(Path(tmp))
