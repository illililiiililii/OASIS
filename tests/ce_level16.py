"""OASIS offline H.264 phone-parameter controls. No DSP execution, phone bytes or devices."""
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import unpack_from

import av
import pefile
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
import ce_dsp15 as stock
import emulate_ce_usb
from sps15 import inspect
from verify_ce_vid1_matrix import StreamProbe, decoder, planar_bytes, uyvy_bytes

LIMIT = 300 * 1024
ROOT = Path(__file__).resolve().parents[1]


def ue(n):
    suffix = format(n + 1, 'b')
    return '0' * (len(suffix) - 1) + suffix


def align(bits):
    bits += '0' * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, 'big')


def nal(header, payload):
    # The generated nonzero PCM samples and short headers need no EPB.
    assert b'\0\0' not in payload
    return b'\x00\x00\x00\x01' + bytes([header]) + payload


def seed():
    # Construct a fresh, timing-free baseline SPS. Never edit any existing NAL.
    sps = bytes([66, 0, 31]) + align(ue(0)+ue(0)+ue(2)+ue(1)+'0'+ue(49)+ue(29)+'11001')
    pps = align(ue(0)*2+'00'+ue(0)*3+'000'+ue(0)*3+'1001')
    headers = nal(0x67, sps) + nal(0x68, pps)
    # IDR: all I16x16 DC, no chroma residual, luma DC TotalCoeff=0.
    bits = ue(0)+ue(2)+ue(0)+'0000'+ue(0)+'00'+ue(0)+ue(1)
    data = nal(0x65, align(bits + (ue(3)+ue(0)+ue(0)+'1')*1500+'1'))
    return headers, data


def step(n):
    # P slice with one I_PCM macroblock. The rest must reference the preceding frame.
    index = n % 1500
    y = 32 + n % 180
    bits = ue(0)+ue(0)+ue(0)+format(n % 16, '04b')+'000'+ue(0)+ue(1)
    head = align(bits + ue(index) + ue(30))
    tail = (ue(1499-index) if index < 1499 else '') + '1'
    return nal(0x41, head+bytes([y])*256+b'\x80'*128+align(tail))


def reference(frames):
    headers, data = seed()
    metadata = json.loads((ROOT/'docs/research/gd13my-hardware-acceleration/phone15/headers.json').read_bytes())
    assert inspect(headers+data) == metadata
    oracle = bytearray(b'\x80'*576000)
    host = decoder()
    for n in range(frames):
        packet = step(n) if n else headers + data
        if n:
            mb = n % 1500
            base = (mb//50)*16*800 + (mb%50)*16
            for pos in range(base, base+16*800, 800):
                oracle[pos:pos+16] = bytes([32+n%180])*16
        frame, = host.decode(av.Packet(packet))
        assert not frame.is_corrupt and frame.pict_type == (2 if n else 1)
        assert planar_bytes(frame) == oracle, n
        yield packet, frame
    assert not host.decode(None)


def fill(n):
    assert n>=6
    return nal(12, b'\xff'*(n-6)+b'\x80')


def runtime(build, mode, count, boundary=0):
    assert sha256((build/'i30usb.dll').read_bytes()).hexdigest() == (
        '7f5adec6d25d45ad926c5cf96465a1a44895dd56da7a62deb191aa28431e96d2')
    emulate_ce_usb.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    probe = StreamProbe(build,mode,800,480)
    handle = probe.open_decoder()
    assert handle
    headers, data = seed()
    expected_submissions = 0 if mode=='no-device' or boundary>LIMIT else (
        2 if mode=='second-decode-fails' else count)
    for n,(packet,frame) in enumerate(reference(count)):
        if not n:
            if boundary:
                packet += fill(boundary-len(packet))
                assert len(packet)==boundary
            assert probe.send(handle,headers)==0 and not probe.outputs
            sent = probe.send(handle,packet[len(headers):],expected=packet)
        else:
            sent = probe.send(handle,packet)
        assert sent==1 and len(probe.outputs)==1, (n,sent,probe.decodes)
        hardware_stub = n<expected_submissions and (mode!='second-decode-fails' or n==0)
        assert probe.outputs.pop()==(uyvy_bytes(frame) if hardware_stub else planar_bytes(frame)), n
    probe.call('i30_video_close',handle)
    assert probe.decodes==expected_submissions, probe.decodes
    quarantined = mode=='second-decode-fails'
    assert not probe.allocations
    assert (probe.claim_open,probe.device_open,len(probe.buffers))==(quarantined,quarantined,2*quarantined)
    print('RC5',mode,'frames',count,'first size',boundary or len(headers+data),
          'mock submissions',probe.decodes,'retained maps',len(probe.buffers),flush=True)


def driver(base):
    # Differential dispatch only, use the existing paired .061 ARM controls.
    root=base/'rom'
    raw=(root/'videodev.dll').read_bytes()
    assert sha256(raw).hexdigest()=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    code=pefile.PE(data=raw).get_memory_mapped_image()
    dsp=stock.load(root,Path(os.environ['GD13MY_HOME_EXPORTS']))
    body=stock.response(root,base/'gnu/tic6x-dis.exe')

    def send(packet):
        f=stock.Pipe(code,dsp,body,None,None)
        addr=0x33000000
        touches=[]
        def track(cpu,access,a,size,value,user):
            touches.append((access,a,size))
        for cpu in (f.c,f.bridge.c):
            cpu.mem_map(addr,0x50000)
            cpu.mem_write(addr,packet)
            cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,track,begin=addr,end=addr+len(packet)-1)
        assert f.io(stock.INIT)==(1,0)
        f.set(stock.REQUEST+0x20,addr,0,len(packet),0x34000000)
        assert f.io(stock.DECODE)==(1,0)
        assert len(f.trace)==5 and unpack_from('<2I',f.trace[-1],12)==(addr,len(packet))
        assert f.io(stock.CLEAN)==(1,0xdededede)
        f.close()
        assert not touches
        return b''.join(f.trace)

    from sps15 import packets
    group=[]
    for level in (30,31):
        seq=packets(level,27,2)
        packet=next(seq)
        assert inspect(packet)['sps']['level_idc']==level
        list(seq)
        group.append(packet)
    group.extend([b''.join(seed()),step(1)])
    # Deliberately invalid data only in the offline driver model.
    group.append(b'\x77'*512)
    fixed=[send(packet+fill(65536-len(packet))) for packet in group]
    assert len(set(fixed))==1
    print('five same-size driver TX traces',sha256(fixed[0]).hexdigest(),flush=True)
    for n in [LIMIT,LIMIT+1]:
        large=group[2]+fill(n-len(group[2]))
        assert send(large)[:-64]==fixed[0][:-64]
    print('driver forwarded 307200 and 307201, no CPU input accesses in model',flush=True)


def history(build):
    """Fill the bounded GOP with valid filler NALs, then force replay on P."""
    probe = StreamProbe(build,'normal',800,480)
    # This invocation must replay multiple AUs before delivering one visible P.
    probe.instruction_limit = 500000000
    probe.timeout_us = 90000000
    handle = probe.open_decoder()
    assert handle
    used = 0
    for i,(packet,frame) in enumerate(reference(9)):
        if i < 7:
            size = 299593 if i < 6 else 299594
            packet += fill(size-len(packet))
            used += len(packet)
        assert probe.send(handle,packet)==1 and probe.decodes==min(i+1,7)
        assert len(probe.outputs)==1
        assert probe.outputs.pop()==(uyvy_bytes(frame) if i<7 else planar_bytes(frame))
    probe.call('i30_video_close',handle)
    assert not (probe.allocations or probe.claim_open or probe.device_open or probe.buffers)
    assert used==2097152
    print('RC5 history capacity',used,'then h264bsd P replay',flush=True)


def main():
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stock_base',type=Path)
    cli.add_argument('rc5',type=Path)
    cli.add_argument('--host-frames',type=int,default=5400)
    cli.add_argument('--arm-frames',type=int,default=33)
    opts=cli.parse_args()
    if not __debug__ or min(opts.host_frames,opts.arm_frames)<2:
        raise ValueError('enable assertions and provide at least two frames')
    driver(opts.stock_base)
    total=0
    first_over=None
    digest=sha256()
    for i,(au,frame) in enumerate(reference(opts.host_frames)):
        total+=len(au)
        digest.update(au)
        if total>2097152 and first_over is None:
            first_over=i+1
    print('host',av.__version__,opts.host_frames,digest.hexdigest(),total,first_over,flush=True)
    for length in [LIMIT,LIMIT+1]:
        runtime(opts.rc5,'normal',2,length)
    for mode in ('normal','no-device','second-decode-fails'):
        runtime(opts.rc5,mode,opts.arm_frames)
    history(opts.rc5)


if __name__=='__main__':
    main()
