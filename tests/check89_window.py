"""Reproduce the PC USB mass-storage workload without mounting any disk."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from struct import pack
from tempfile import TemporaryFile
from time import perf_counter_ns,thread_time_ns
from gd13my_musb import UsbTransferPending,UsbTransferError
from oasis89_window import ReadOnlyUsbStorage,Window89


def cbw(n,offset=0,code=0x28):
    cdb=pack('>BBIBHB',code,0,offset,0,n,0)
    return pack('<4sIIBBB16s',b'USBC',209,n*512,128 if code==0x28 else 0,0,10,cdb)


def check_empty(port):
    assert not port.incoming
    try:port.read(129,512)
    except UsbTransferPending:return
    raise AssertionError('idle issued a packet')


def compare(f):
    a,b=(cls(f) for cls in (ReadOnlyUsbStorage,Window89))
    packets=0
    for length,block in ((0,512),(1,64),(19,511),(3,1),(2048,512)):
        for port in (a,b):
            port.write(1,cbw(length))
        while a.incoming:
            pkt=a.read(129,block)
            other=b.read(129,block)
            assert type(pkt) is type(other) is bytes and pkt==other
            assert a.transfers[-1]==b.transfers[-1]
            packets+=1
        for port in (a,b):check_empty(port)
    for port in (a,b):
        port.write(1,cbw(64))
        assert len(port.read(129,512))==512
        try:port.write(1,cbw(1))
        except UsbTransferError:pass
        else:raise AssertionError('overlapping CBW')
        port.reset()
        check_empty(port)
        port.write(1,cbw(1,2048))
        assert port.read(129,512)==b''
        assert port.read(129,512)==pack('<4sIIB',b'USBS',209,512,1)
        try:port.write(1,cbw(1,code=42))
        except UsbTransferError:pass
        else:raise AssertionError('write admitted')
        check_empty(port)
    assert a.report()==b.report()
    return packets


def trial(f,cls):
    port=cls(f)
    digest=sha256()
    t=thread_time_ns()
    wall=perf_counter_ns()
    port.write(1,cbw(2048))
    payload=port.incoming[0]
    if cls is Window89:assert payload.readonly and payload.nbytes==1048576
    for k in range(2048):
        part=port.read(129,512)
        assert len(part)==512
        digest.update(part)
    tail=port.read(129,512)
    elapsed=perf_counter_ns()-wall
    dt=thread_time_ns()-t
    assert tail==pack('<4sIIB',b'USBS',209,0,0)
    assert port.transfers[-1]['data_sent']==1048576 and not port.incoming
    return elapsed,dt,digest.hexdigest()


def run(folder):
    data=bytes(range(256))*4096
    pin=sha256(data).hexdigest()
    costs={'reference':[],'window':[]}
    thread={'reference':[],'window':[]}
    with TemporaryFile(dir=folder) as f:
        f.write(data)
        f.flush()
        packets=compare(f)
        for order in range(10):
            for k in ((0,1) if order%2==0 else (1,0)):
                ns,ticks,digest=trial(f,(ReadOnlyUsbStorage,Window89)[k])
                assert digest==pin
                costs[('reference','window')[k]].append(ns)
                thread[('reference','window')[k]].append(ticks)
        f.seek(0)
        assert f.read()==data
    return dict(payload=pin,packets=packets,bytes=1048576,old_suffix_copy_B=512*2048*2047//2,
                coarse_thread_ns=thread,wall_ns=costs,median_wall_ns={k:median(v) for k,v in costs.items()})


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    import sys
    root=Path(__file__).resolve().parents[1]
    dest=root.parent/'Workspace'/'astra89'
    assert dest.resolve()==dest and dest.is_dir()
    report=run(dest)
    print(report['packets'],report['median_wall_ns'],flush=True)
    if sys.argv[1:]==['--record']:
        path=root/'docs/research/gd13my-hardware-acceleration/oasis89/storage-wall.json'
        with path.open('x') as fd:json.dump(report,fd,indent=2);fd.write('\n')
