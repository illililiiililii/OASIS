"""Independent PC92 ARM decode, conversion, ownership, and fixed-input order test."""
import ctypes as c
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import sys
from random import Random
from statistics import median
from time import perf_counter_ns,process_time_ns
import unittest

import psutil
from pack96_pc import PIN,load,packer
from pc92_color import uyvy
from test_color92 import Packed,OUT
from test_host92 import packets,VideoDevice,ARENA,INPUT,OUTPUT,DATA,PLANES,av,decoder,planar_bytes


class Native(Packed):
    def setUp(self):
        super().setUp()
        self.host.dispose()
        self.host=VideoDevice(self.guest,self.fixture,color=True,packed=True,plane_trial=True,pack_trial=True)

    def tearDown(self):
        self.host.dispose()
        self.assertIsNone(self.host.owner)
        self.assertIsNone(self.host.hook)
        self.assertIsNone(self.host.codec)

    def test_unaligned_empty_overlap_and_guards(self):
        fn=load()
        data=Random(96).randbytes(OUTPUT)
        before=b'Q'*17
        after=b'Z'*19
        a=c.create_string_buffer(before+data+after)
        b=c.create_string_buffer(before+b'X'*768000+after)
        p,q=c.addressof(a)+17,c.addressof(b)+17
        for args in ((0,OUTPUT,q,768000),(p,OUTPUT,0,768000),(p,OUTPUT-1,q,768000),
                     (p,OUTPUT,q,767999),(q,OUTPUT,q-1,768000),(q,OUTPUT,q+1,768000)):
            self.assertEqual(fn(*args),0)
        self.assertEqual(b.raw,before+b'X'*768000+after+b'\0')
        self.assertEqual(fn(p,OUTPUT,q,768000),1)
        self.assertEqual(b.raw,before+uyvy(data)+after+b'\0')
        self.assertEqual(a.raw,before+data+after+b'\0')

    def test_frozen_result_and_owner(self):
        convert=packer()
        source=Random(97).randbytes(OUTPUT)
        first=convert(source)
        for invalid in (source[1:],source+b'x',bytearray(source)):
            self.assertRaises(ValueError,convert,invalid)
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.assertRaises(ValueError,pool.submit(convert,source).result)
        self.assertEqual(convert(bytes(OUTPUT)),bytes(768000))
        self.assertEqual(first,uyvy(source))


def snapshot():
    p=psutil.Process()
    return dict(handles=p.num_handles(),threads=p.num_threads(),private=p.memory_info().private)


class Group(Native):
    def setUp(self):
        super().setUp()
        self.host.dispose()
        self.host=VideoDevice(self.guest,self.fixture,color=True,packed=True,plane_trial=True,
                              pack_trial=True,group_trial=True)


def measure(grouping=False,desktop=False):
    if grouping and desktop:
        raise ValueError('choose one experiment')
    if not __debug__:
        raise ValueError('full checks required')
    Native.setUpClass()
    stream=list(packets(31,30,24))
    presented=72 if grouping else 69
    ref=decoder()
    images=[planar_bytes(ref.decode(av.Packet(packet))[0])for packet in stream]
    expected=[uyvy(s)for s in images]
    assert len(images)==24
    def cycle(use):
        case=Native()
        case.setUp()
        case.host.dispose()
        stack=ExitStack()
        if desktop:
            from oasis90_drive import desktop_video
            from oasis89_cp import address_registers,scalar_registers,scalar_writes
            host=case.host=desktop_video(case.guest,case.fixture,True,True,VideoDevice,pack=use)
        else:
            host=case.host=VideoDevice(case.guest,case.fixture,color=True,packed=True,desktop=not grouping,
                                    direct_desktop=not grouping,plane_trial=True,pack_trial=use or grouping,
                                    group_trial=use and grouping)
        guard=b'Z'*16
        elapsed=cpu=0
        started=perf_counter_ns()
        began=process_time_ns()
        try:
            if desktop:
                for adapter in (address_registers,scalar_registers,scalar_writes):
                    stack.enter_context(adapter(case.cpu))
            for round_no in range(3):
                assert case.call('decoder_open')==0
                for i,packet in enumerate(stream):
                    case.cpu.mem_write(DATA,packet)
                    assert case.call('decoder_step',DATA,len(packet),PLANES)==0
                    assert case.cpu.mem_read(ARENA+INPUT,OUTPUT)==images[i]
                    if not grouping and i==round_no+1:
                        continue
                    case.cpu.mem_write(OUT-16,b'Z'*768032)
                    start=perf_counter_ns()
                    t=process_time_ns()
                    assert case.call('decoder_pack',OUT,768000,1600)==1
                    cpu+=process_time_ns()-t
                    elapsed+=perf_counter_ns()-start
                    assert case.cpu.mem_read(OUT-16,768032)==guard+expected[i]+guard
                assert case.call('decoder_close')==0 and host.owner is None and host.codec is None
            assert (host.opens,host.closes,host.colors,host.decoded,host.color_miss)==(3,3,presented,72,0)
            if grouping:
                result=host.finish()
                assert result['i420']==sha256(b''.join(images)*3).hexdigest()
                assert result['uyvy']==sha256(b''.join(expected)*3).hexdigest()
        finally:
            try:
                stack.close()
            finally:
                case.tearDown()
        return dict(native=use,arm_ms=elapsed/1e6,cpu_ms=cpu/1e6,paint_ms=host.color_ns/1e6,
                    total_ms=(perf_counter_ns()-started)/1e6,total_cpu_ms=(process_time_ns()-began)/1e6,
                    callbacks_ms=(host.total_ns+host.color_ns)/1e6,
                    decode_ms=host.decode_ns/1e6,service_ms=host.total_ns/1e6,resources=snapshot())
    cycle(False)
    cycle(True)
    first=snapshot()
    rows=[cycle(x)for x in [False,True,True,False,True,False,False,True]]
    stats={key:[median(r[key]for r in rows if r['native']==v) for v in (False,True)]
           for key in ('arm_ms','cpu_ms','paint_ms','decode_ms','service_ms','total_ms','total_cpu_ms','callbacks_ms')}
    return dict(grouping=grouping,desktop=desktop,helper=PIN,frames_per_row=72,presented_per_row=presented,sessions_per_row=3,
                i420=sha256(b''.join(images)).hexdigest(),uyvy=sha256(b''.join(expected)).hexdigest(),
                medians=stats,initial=first,rows=rows,after=snapshot())


if __name__=='__main__':
    if sys.argv[1:] not in ([],['group'],['desktop']):
        raise ValueError('optional group or desktop mode')
    print(json.dumps(measure(sys.argv[1:]==['group'],sys.argv[1:]==['desktop']),indent=2,allow_nan=False))
