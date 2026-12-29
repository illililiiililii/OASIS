"""PC video teardown under mixed normal, rejected and interrupted ARM sessions."""
from contextlib import ExitStack
import gc
from hashlib import sha256
import json
from time import monotonic,sleep

import av
import psutil
from check92_packets import encoded_packets,confirm,THREADS
from check92_slices import snapshot
from pc92_color import uyvy
from test_host92 import ARENA,INPUT,DATA,PLANES,OUTPUT,decoder,planar_bytes
from test_color92 import OUT
from test_lifetime95 import Lifetime


def cycle(packets,reference,round_id):
    # A stopped virtual ARM process has no further callbacks. Keep references
    # until invalidation has been checked, then release all fixture state.
    case=Lifetime('test_cancel_inflight_terminal_no_rebind')
    case.setUp()
    decoded=aborts=rejected=normal=0
    guard=b'\xad'*16
    with ExitStack() as stack:
        stack.callback(case.host.dispose)
        for outcome in ('normal','reject','normal','abort'):
            codec=case.start()
            cut={'normal':42,'reject':round_id%12,'abort':1+(7*round_id)%42}[outcome]
            for packet,(planar,packed) in zip(packets[:cut],reference[:cut],strict=True):
                cpu=case.cpu
                cpu.mem_write(DATA,packet)
                assert case.call('decoder_step',DATA,len(packet),PLANES)==0
                assert cpu.mem_read(ARENA+INPUT,OUTPUT)==planar
                cpu.mem_write(OUT-16,guard)
                cpu.mem_write(OUT+768000,guard)
                assert case.call('decoder_pack',OUT,768000,1600)==1
                assert cpu.mem_read(OUT-16,768032)==guard+packed+guard
                decoded+=1
            if outcome=='abort':
                aborts+=1
                break
            if outcome=='reject':
                case.cpu.mem_write(DATA,b'bad picture')
                assert case.call('decoder_step',DATA,11,PLANES)!=0
                assert codec.failed
                rejected+=1
            else:
                normal+=1
            assert case.call('decoder_close')==0 and not case.allocated
            assert codec.codec is None and not case.host.owner and not case.host.codec
    assert codec.failed and codec.codec is None and case.host.hook is None
    assert case.host.disposed and case.host.owner is None and case.host.codec is None
    assert case.host.decoded==case.host.colors==decoded and not case.host.color_miss
    assert case.host.opens==4 and case.host.closes==3 and case.host.rejected==1
    return dict(normal=normal,rejected=rejected,aborted=aborts,pictures=decoded)


def measure():
    p=psutil.Process()
    if not __debug__ or p.cpu_affinity()!=[8,9,10,11]:
        raise ValueError('isolated CPU pool required')
    packets=list(encoded_packets(THREADS))
    confirm([(len(x),sha256(x).hexdigest())for x in packets])
    source=decoder()
    reference=[]
    for packet in packets:
        frame,=source.decode(av.Packet(packet))
        raw=planar_bytes(frame)
        reference.append((raw,uyvy(raw)))
    assert not source.decode(None)
    del source
    Lifetime.setUpClass()
    cycle(packets,reference,0)
    def resources():
        gc.collect()
        sleep(.1)
        return snapshot(p)
    begin=monotonic()
    start=resources()
    print(json.dumps(dict(initial=start)),flush=True)
    for i in range(1,49):
        if monotonic()-begin>660 or psutil.virtual_memory().available<3500*1024**2:
            raise RuntimeError('resource hold')
        row=cycle(packets,reference,i)
        if not i%4:
            row['closed']=resources()
            if row['closed']['private']>start['private']+128*1024**2:
                raise RuntimeError('private memory growth')
        row.update(index=i,elapsed=round(monotonic()-begin,3))
        print(json.dumps(row,allow_nan=False),flush=True)


if __name__=='__main__':
    measure()
