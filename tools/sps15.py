"""Inspect AVC parameter prefixes without retaining phone packets or screen data."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from struct import unpack
import sys


class Bits:
    def __init__(self, ebsp):
        if len(ebsp) > 1024:
            raise ValueError('parameter limit')
        self.data = ebsp.replace(b'\0\0\3', b'\0\0')
        self.pos = 0

    def get(self, n=1):
        if self.pos+n > 8*len(self.data):
            raise ValueError('truncated prefix')
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.data[self.pos//8] >> (7-self.pos%8)) & 1)
            self.pos += 1
        return v

    def ue(self, limit=65535):
        n = 0
        while not self.get():
            n += 1
            if n > 31:
                raise ValueError('overflow')
        result = (1 << n) - 1 + self.get(n)
        if result > limit:
            raise ValueError('out of range')
        return result

    def se(self):
        u = self.ue(0xfffffffe)
        return (u+1)//2 if u&1 else -(u//2)


def sequence(ebsp):
    b = Bits(ebsp)
    profile, flags, level, sid = b.get(8), b.get(8), b.get(8), b.ue(31)
    if flags & 3 or profile not in (66, 77, 88, 100, 110, 122, 244):
        raise ValueError('unsupported SPS')
    chroma, depth, separate = 1, 8, 0
    if profile >= 100:
        chroma = b.ue(3)
        separate = b.get() if chroma==3 else 0
        depth = 8+b.ue(6)
        b.ue(6)
        b.get()
        if b.get():
            for i in range(12 if chroma==3 else 8):
                if b.get():
                    last = new = 8
                    for _ in range(16 if i<6 else 64):
                        if new:
                            new = (last+b.se()) & 255
                        last = new or last
    frame_bits = b.ue(12)+4
    poc = b.ue(2)
    if poc==0:
        b.ue(12)
    if poc==1:
        b.get()
        b.se()
        b.se()
        for _ in range(b.ue(255)):
            b.se()
    refs = b.ue(16)
    b.get()
    w, h = b.ue()+1, b.ue()+1
    progressive = b.get()
    if not progressive:
        b.get()
    h *= 2-progressive
    b.get()
    crop = [b.ue() for _ in range(4)] if b.get() else [0]*4
    cw = 2 if chroma in (1,2) else 1
    ch = (2 if chroma==1 else 1)*(2-progressive)
    width, height = 16*w-cw*sum(crop[:2]), 16*h-ch*sum(crop[2:])
    if min(width,height)<=0:
        raise ValueError('invalid crop')
    timing = None
    if b.get():  # VUI through timing_info_present_flag
        if b.get() and b.get(8)==255:
            b.get(32)
        if b.get():
            b.get()
        if b.get():
            b.get(4)
            if b.get():
                b.get(24)
        if b.get():
            b.ue()
            b.ue()
        if b.get():
            tick, scale, fixed = b.get(32), b.get(32), b.get()
            if not tick or not scale:
                raise ValueError('invalid timing')
            timing = dict(tick=tick, scale=scale, fixed=fixed,
                          scale_over_two_ticks=str(Fraction(scale, 2*tick)))
    return dict(profile_idc=profile, constraints=flags, level_idc=level, sps_id=sid,
                chroma=chroma, separate_planes=separate, luma_bits=depth,
                frame_num_bits=frame_bits, poc_type=poc, max_num_ref_frames=refs,
                frame_mbs_only=progressive, coded=[16*w,16*h], visible=[width,height],
                picture_mbs=w*h, timing=timing)


def picture(ebsp):
    b = Bits(ebsp)
    pps_id, sps_id, cabac = b.ue(255), b.ue(31), b.get()
    b.get()
    groups = b.ue(7)+1
    if groups!=1:
        raise ValueError('unsupported FMO')
    return dict(pps_id=pps_id, sps_id=sps_id, cabac=cabac, groups=groups,
                default_l0=b.ue(31)+1, default_l1=b.ue(31)+1)


def inspect(data):
    """First VCL parameter selection only. Not a bitstream validator."""
    sps, pps = {}, {}
    for n in re.split(rb'\x00\x00+\x01',data)[1:]:
        if not n or n[0]&128:
            raise ValueError('NAL header')
        kind = n[0]&31
        if kind==7:
            s = sequence(n[1:])
            sps[s['sps_id']] = s
        elif kind==8:
            p = picture(n[1:])
            pps[p['pps_id']] = p
        elif kind in (1,5):
            b = Bits(n[1:33])
            first, mode, pid = b.ue(), b.ue(9)%5, b.ue(255)
            p = pps.get(pid)
            if not p or p['sps_id'] not in sps:
                raise ValueError('missing selected parameters')
            seq = sps[p['sps_id']]
            if first>=seq['picture_mbs']:
                raise ValueError('first_mb')
            return dict(sps=seq, pps=p, first_slice='PBI'[mode] if mode<3 else ('SP','SI')[mode-3],
                        idr=kind==5, nal_ref_idc=n[0]>>5)
    raise ValueError('missing first slice')


def instrument(base):
    """Observe only the first FF10 parameter set while the input pointer is live."""
    import pefile
    from unicorn import UcError
    from unicorn.arm_const import UC_ARM_REG_PC
    from gd13my_arm import translate
    from stage_ff10 import WORK, pinned
    with pefile.PE(data=pinned(WORK/'accel9-ce/probe3/i30sf9.dll')) as pe:
        section, = [s for s in pe.sections if s.Name.rstrip(b'\0')==b'.text']
        code, start = section.get_data(), section.VirtualAddress
        literal = pe.get_dword_at_rva(0x12e4) - pe.OPTIONAL_HEADER.ImageBase

    class Header(base):
        remaining15 = 0
        pos15 = 0
        done15 = False

        def sample15(self, cpu):
            def read(va, n):
                if va < 4096 or va+n>2**32:
                    raise ValueError('unmapped')
                out = bytearray()
                while n:
                    target = translate(cpu, va)
                    take = min(n,4096-(va&4095))
                    if not target or target.physical is None or not self.contains_ram(target.physical,take):
                        raise ValueError('unmapped')
                    out.extend(cpu.mem_read(target.physical,take))
                    n -= take
                    va += take
                return bytes(out)
            pc = cpu.reg_read(UC_ARM_REG_PC)
            if pc&3:
                return
            sig = read(pc,32)
            off = code.find(sig)
            if off<0 or code.find(sig,off+1)>=0:
                return
            image = pc-start-off
            if image<=0 or image&4095 or read(image+0x11b8,16)!=code[0x11b8-start:0x11c8-start]:
                return
            addr, = unpack('<I',read(image+0x12e4,4))
            if addr!=image+literal:
                return
            packet, = unpack('<I',read(addr,4))
            buf,size = unpack('<II', read(packet+24,8))
            if 0<size<=524288:
                return inspect(read(buf,min(size,16384)))

        def poll_devices(self, cpu):
            if not self.done15 and self.clock_units>=self.next_poll_units:
                log=self.uart.output
                if len(log)>self.pos15:
                    tail=log[max(0,self.pos15-21):]
                    if b'FF10: opened scalar' in tail or b'FF10: buffered params' in tail:
                        self.remaining15=256
                    self.pos15=len(log)
                if self.remaining15:
                    self.remaining15-=1
                    try:
                        record=self.sample15(cpu)
                    except (ValueError,UcError):
                        record=None
                    if record:
                        self.done15=True
                        with Path(self.output).with_suffix('.sps15.json').open('x') as f:
                            print(json.dumps(record,indent=2),file=f)
            return super().poll_devices(cpu)
    return Header


def observe():
    import view_gd13my as v
    v.WindowedRun=instrument(v.WindowedRun)
    adapter=Path(sys.argv[2]).resolve(strict=True)
    sys.path.insert(0,str(adapter.parent))
    sys.argv[:3]=[str(adapter)]
    runpy.run_path(str(adapter),run_name='__main__')


def packets(level, fps, count):
    """Generate deterministic constrained baseline with moving luma and chroma."""
    import av
    if level not in (30,31) or fps not in (27,30) or level==30 and fps>27 or count<2:
        raise ValueError('unsupported experiment')
    enc = av.CodecContext.create('libx264', 'w')
    enc.width, enc.height, enc.pix_fmt = 800, 480, 'yuv420p'
    enc.framerate, enc.time_base, enc.thread_count = fps, Fraction(1,fps), 1
    enc.options = dict(preset='veryfast', profile='baseline', tune='zerolatency',
                       level='3.0' if level==30 else '3.1', qp='24')
    enc.options['x264-params']='keyint=30:scenecut=0:bframes=0:ref=1:repeat-headers=1'
    for idx in range(count):
        frame = av.VideoFrame(800,480,'yuv420p')
        frame.pts = idx
        for component, plane in enumerate(frame.planes):
            step=29-5*component
            row=bytes(32+24*((x//step+component)%8) for x in range(plane.width))
            shift=(idx*(component+3))%len(row)
            row=row[shift:]+row[:shift]+bytes(plane.line_size-plane.width)
            plane.update(row*plane.height)
        packet, = enc.encode(frame)
        yield bytes(packet)
    if enc.encode(None):
        raise ValueError('unexpected pending frame')


def run(level, fps, count, arm=None, mode='normal'):
    from verify_ce_vid1_matrix import StreamProbe, decoder, planar_bytes, uyvy_bytes
    import av
    if not __debug__:
        raise ValueError('enable probe assertions')
    host = decoder()
    probe = None
    if arm is not None:
        import os
        import emulate_ce_usb
        emulate_ce_usb.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
        probe = StreamProbe(arm,mode,800,480)
        handle = probe.open_decoder()
        assert handle
    stream, digest, vcl = sha256(), sha256(), sha256()
    idrs = 0
    last = None
    for packet in packets(level,fps,count):
        stream.update(packet)
        for n in re.split(rb'\x00\x00+\x01',packet):
            if n and n[0]&31 in (1,5):
                vcl.update(len(n).to_bytes(4,'big'))
                vcl.update(n)
            if n and n[0]&31==5:
                idrs += 1
                info = inspect(packet)
                s = info['sps']
                assert s['profile_idc']==66 and s['level_idc']==level and s['picture_mbs']==1500
                assert s['timing']['scale_over_two_ticks']==str(fps) and s['timing']['fixed']
                assert s['max_num_ref_frames']==1 and not info['pps']['cabac'] and info['idr']
        frame, = host.decode(av.Packet(packet))
        assert not frame.is_corrupt
        yuv = planar_bytes(frame)
        assert yuv != last
        last = yuv
        digest.update(yuv)
        if probe:
            assert probe.send(handle,packet)==1 and len(probe.outputs)==1
            assert probe.outputs.pop()==(uyvy_bytes(frame) if mode=='normal' else yuv)
    assert not host.decode(None) and idrs==(count+29)//30
    if probe:
        probe.call('i30_video_close', handle)
        assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open)
        assert probe.decodes==(count if mode=='normal' else 0)
    return dict(level=level,fps=fps,frames=count,idrs=idrs,stream=stream.hexdigest(),
                vcl=vcl.hexdigest(),i420=digest.hexdigest(),mode=mode if probe else 'host',
                pyav=av.__version__, ffmpeg=av.library_versions['libavcodec'])


def verify_bundle(path,arm=None):
    """Never load executables or extract paths. Check the two supplied IDRs."""
    import zipfile
    from io import BytesIO
    import av
    from verify_ce_vid1_matrix import StreamProbe, decoder, planar_bytes, uyvy_bytes
    if not __debug__ or path.stat().st_size!=50233:
        raise ValueError('unexpected archive or disabled assertions')
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!='459d88c7188fac4228215c2137a27e5f90cd2b05f7534d72482a0c5f563d9c18':
        raise ValueError('unexpected archive')
    if arm:
        import os
        import emulate_ce_usb
        emulate_ce_usb.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    with zipfile.ZipFile(BytesIO(blob)) as z:
        for level,fps in ((30,25),(31,30)):
            name=f'bp{level}_800x480_{fps}'
            packet=z.read(name+'.264')
            expected=z.read(name+'.i420')
            result=inspect(packet)
            s=result['sps']
            assert s['profile_idc']==66 and s['level_idc']==level and s['coded']==[800,480]
            assert s['timing']['scale_over_two_ticks']==str(fps) and s['max_num_ref_frames']==1
            assert not result['pps']['cabac'] and result['idr']
            host=decoder()
            frame,=host.decode(av.Packet(packet))
            assert not host.decode(None) and not frame.is_corrupt and planar_bytes(frame)==expected
            if arm:
                for mode in ('normal','no-device'):
                    probe=StreamProbe(arm,mode,800,480)
                    h=probe.open_decoder()
                    assert h and probe.send(h,packet)==1
                    assert probe.outputs==[uyvy_bytes(frame) if mode=='normal' else expected]
                    assert probe.decodes==int(mode=='normal')
                    probe.call('i30_video_close',h)
                    assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open)
            yield dict(name=name,i420=sha256(expected).hexdigest(),header=result,
                       arm_mock_and_h264bsd=bool(arm))


if __name__=='__main__' and sys.argv[1:2]==['observe']:
    observe()
elif __name__=='__main__':
    import argparse
    args=argparse.ArgumentParser()
    args.add_argument('--arm',type=Path)
    args.add_argument('--frames',type=int,default=64)
    args.add_argument('--inspect',type=Path)
    args.add_argument('--bundle',type=Path)
    opts=args.parse_args()
    if not __debug__:
        raise RuntimeError('enable assertions for diagnostic checks')
    if opts.bundle:
        for row in verify_bundle(opts.bundle,opts.arm):
            print(json.dumps(row))
    elif opts.inspect:
        with opts.inspect.open('rb') as f:
            print(json.dumps(inspect(f.read(524288)),indent=2))
    else:
        for test in (('normal','no-device') if opts.arm else ('host',)):
            prev=None
            for l,hz in ((30,27),(31,27),(31,30)):
                obs=run(l,hz,opts.frames,opts.arm,test)
                print(json.dumps(obs),flush=True)
                if prev:
                    assert prev['i420']==obs['i420'] and prev['vcl']==obs['vcl']
                prev=obs
