"""OASIS: .061 read-only stock media, volatile MMC, real guest code, synthetic tuner/camera.
Run from Repo with tools and src on PYTHONPATH. No transport to real devices.
"""
from argparse import Namespace
from pathlib import Path
from queue import SimpleQueue
from threading import Event
from time import monotonic
import sys,os,hashlib
import verify_gd13my_virtual_phone as v
from oasis32_view import ROM,lab
from oasis_guest_core import Bench

import ctypes as C
import struct
from oasis_surface import Surface

LCD0=0x84177000
LCD1=0x841c9800
SPAN=352*240*2
END=LCD1+SPAN
MAPEND=(END+4095)&~4095

class TvWrites(Surface):
    """ONLY the three stock TV surfaces in the anonymous PC guest.
    No ARM-side token, command, status or pixel writes from this observer."""
    token=None
    def __init__(self,run):
        super().__init__()
        self.run=run
        self.storage=run.tv_ram
        self.mapped=False

    def submit(self,cpu,payload):
        tag,dest,_,src,n=struct.unpack_from('<5I',payload)
        pitch=struct.unpack_from('<I',payload,44)[0]
        if (tag&65535!=0x803 or self.active or self.pending or
            dest not in (LCD0,LCD0+SPAN,LCD1) or pitch!=704 or
            not 0<n<=300*1024 or not 0x83600000<=src<src+n<=0x83ac1f20 or
            not self.run.regs.get(0x55c,0)&1 or
            dest in (self.run.regs.get(0x54c),self.run.regs.get(0x550))):
            raise ValueError(('unverified stock TV layout',payload.hex(),self.run.regs))
        self.seq+=1
        self.length=n
        self.src=src
        self.dest=dest
        self.begin(dest)
        self.foot.size=SPAN
        self.run.mark('frame',self.seq,hex(src),hex(dest),n,pitch)

    def install(self,lib,cpu,callback_type):
        if not self.mapped:
            lib.map_ram(cpu,LCD0,len(self.storage),self.storage)
            self.mapped=True
        fn=C.cast(lib.c6x_surface_write,callback_type)
        lib.watch_writes(cpu,LCD0,END-1,fn,C.byref(self.foot))

    def dma(self,dst,size):
        if dst<END and dst+size>LCD0:
            raise ValueError('unverified DMA to display')

    def complete(self,cpu,response,drop=False):
        if drop or not self.active:
            raise ValueError('missing TV operation')
        info=self.finish()
        self.seal()
        info.update(missing=self.map[:SPAN].count(0),consumed=int.from_bytes(response[24:28],'little'),
                    reply_data=response[:28].hex())
        raw=bytes(cpu.mem_read(self.dest,SPAN))
        info['sha']=hashlib.sha256(raw).hexdigest()
        from gd13my_countdown import marker
        try:
            info['id']=marker(352,240,lambda x,y:raw[(352*y+x)*2+1])
        except ValueError:
            info['id']=None
        self.run.mark('written',self.seq,info)
        if info['outside']:
            raise ValueError('TV store outside current buffer')
        self.pending=self.seq
        return info

    def acknowledge(self,cpu):
        if self.pending is None or self.foot.bad:
            raise ValueError('unexpected TV IRQ or late write')
        self.run.mark('irq-ack',self.pending)
        self.pending=None

class Stock(Bench):
    def map_main_ram(self,start,size):
        if not start<LCD0<MAPEND<start+size:
            return super().map_main_ram(start,size)
        import mmap
        from unicorn import UC_PROT_ALL
        super().map_main_ram(start,LCD0-start)
        self.tv_ram=(C.c_ubyte*(MAPEND-LCD0)).from_buffer(mmap.mmap(-1,MAPEND-LCD0))
        self.cpu.mem_map_ptr(LCD0,MAPEND-LCD0,UC_PROT_ALL,C.addressof(self.tv_ram))
        super().map_main_ram(MAPEND,start+size-MAPEND)

    consent=False
    last=-100
    def flush_serial(self):
        self.uart.drain_diagnostics()
    def mark(self,*a):
        print(round(monotonic()-self.start,2),self.clock_ticks(),*a,flush=True)
    def write_mmio(self,cpu,offset,size,value,target):
        if target[0]==0x48050000 and offset in (0x4bc,0x4c0,0x4cc,0x4dc,0x54c,0x550,0x55c,0x56c):
            if self.regs.get(offset)!=value:
                self.regs[offset]=value
                self.mark('plane',hex(offset),hex(value))
        if target[0]==0x48094000 and offset==0x40 and self.session is not None:
            tag,words,addr=self.queue_entry(0x1c,0x68)
            self.mark('post',hex(tag),words)
        super().write_mmio(cpu,offset,size,value,target)
    def publish_frame(self):
        previous=self.last_frame
        super().publish_frame()
        if self.last_frame is not previous and self.display.uyvy and self.options.pictures:
            bank=self.display.uyvy[-1]
            if bank[0] in (LCD0,LCD0+SPAN,LCD1) and bank[3]&1:
                from gd13my_display import scanout_png
                self.mark('latched',hex(bank[0]),tuple(hex(b) for b in bank[1:]),hashlib.sha256(self.last_frame).hexdigest())
                if self.nshots<18:
                    (self.root/f'lcd{self.nshots}.png').write_bytes(scanout_png(*self.last_frame_size,self.last_frame))
                    self.nshots+=1
        if not self.consent:
            pt=v.navigation_consent_point(self.display,self.uart.output)
            if pt is not None:
                self.tap(*pt)
                self.consent=True
        ctl=self.root/'input'
        if ctl.exists():
            cmd=ctl.read_text().strip().split()
            ctl.unlink()
            self.mark('action',*cmd)
            if cmd==['end']:self.closing.set()
            elif cmd[0]=='tap':self.tap(*map(int,cmd[1:]))
            elif cmd[0]=='rear':self.micom.report_rear_view(bool(int(cmd[1])))
            elif cmd[0]=='tuner':
                for t in self.dmb.values(): t.configure(bool(int(cmd[1])))
            elif cmd==['tv'] or cmd==['dab']:
                # Virtual AV source event only. .061 LibSystem +3188, LibDMB +381c.
                self.micom.reply(bytes((0xe0,2,0x14,0xb9 if cmd==['tv'] else 0xba)))
                self.micom.reply(bytes((0xe0,2,0x1b,self.micom.DISPLAY_REQUESTS['av'])))
            elif cmd[0] in ('radio','media','dmb'):
                for press in (True,False): self.micom.panel_source(cmd[0],press)
        if monotonic()-self.last>5:
            self.last=monotonic()
            self.mark('status',self.consent,self.navigation_ready,self.received,self.acknowledged,
                      self.dmb[0x40].status(),self.dma.dmb_transfers)
            (self.root/'uart').write_bytes(bytes(self.uart.output))
            if self.last_frame:self.save_lcd_snapshot()
    def tap(self,x,y):
        assert 0<=x<800 and 0<=y<480
        for _ in range(10): self.pointer.put((x,y,True))
        self.pointer.put((x,y,False))

import av15_dsp
import pefile
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from gd13my_guest_vid1 import GuestRam
from phase1_rom import expand, inspect_rom
from oasis_dmb24 import checked, DMB
from verify_gd13my_dmb_tuner import DRIVER_SHA256

def observe():
    rom, read = inspect_rom(ROM.read_bytes(), include_reader=True)
    row = next(r for r in rom['contents'] if r['name']=='dmb.dll')
    raw = expand(read(row['stored_va'],row['packed'])[0],row['unpacked'])
    if hashlib.sha256(raw).hexdigest()!=DRIVER_SHA256:
        raise ValueError('not .061 dmb')
    with pefile.PE(data=raw) as p:
        code=p.get_memory_mapped_image()
    with pefile.PE(data=checked(lab.BUILD/'dsp-frame-contract/GDDTDMB.exe',DMB)) as p:
        app=p.get_memory_mapped_image()
    class Trace(av15_dsp.instrument(Stock)):
        def dsp15_log(self,event,**extra):
            if event!="probe": self.mark(event,extra)
            self.dsp15_count+=1

        def watch(self,origin,image,sites):
            def hit(cpu,pc,size,_):
                if self.counts.get(pc,0)>=1024:
                    return
                offset=pc-origin
                try:
                    n=16 if origin==0x10000 else 12
                    if size!=4 or GuestRam(self,pc,n).read()!=image[offset:offset+n]:
                        return
                except (ValueError,UcError):
                    return
                self.counts[pc]=self.counts.get(pc,0)+1
                regs=(UC_ARM_REG_LR,*(UC_ARM_REG_R0+i for i in range(4)))
                if sites[offset] in ('alloc-reply','free-request'):
                    try:
                        self.mark('buffer',sites[offset],GuestRam(self,0x77b194,12).read().hex())
                    except (ValueError,UcError):
                        self.mark('buffer-unreadable')
                self.mark('arm',hex(pc),sites[offset],*(hex(cpu.reg_read(r)) for r in regs))
            for off in sites:
                self.cpu.hook_add(UC_HOOK_CODE,hit,begin=origin+off,end=origin+off)

        def dsp15_bind(self,name,image,origin):
            if name!='dmb.dll':
                return super().dsp15_bind(name,image,origin)
            bases=self.dsp15_aliases.setdefault(name,[])
            if origin not in bases:
                bases.append(origin)
                self.mark('driver',name,hex(origin))
                self.watch(origin,image,{0x4a04:'ioctl',0x5c30:'tune',0x435c:'open',0x48f8:'close'})

        def trace_stock(self):
            self.counts={}
            from oasis32_view import Partition,PyFatBytesIOFS
            with lab.STOCK.open('rb') as disk:
                bounds=lab.disk_partition_ranges(disk.read(512))[0]['lba']
                with PyFatBytesIOFS(Partition(disk,bounds,{})) as fs:
                    raw_av=fs.readbytes('/Application/Av/GDdmedia.exe')
            if hashlib.sha256(raw_av).hexdigest()!='2a65681b0dd27524f08578b2c50fcd9382551736c49d8acdfbbc644a169cc2a7':
                raise ValueError('stock AV')
            with pefile.PE(data=raw_av) as p:
                self.watch(0x10000,p.get_memory_mapped_image(),{
                    0x72784:'start-channel',0x727b4:'request-mode',0x727e4:'scan-all',
                    0x72834:'stop-scan',0x72864:'scan-local'})
            self.watch(0x10000,app,{a-0x10000:n for a,n in (
                (0x46150,'io'),(0x56508,'vid-open'),(0x3f6a0,'stop'),
                (0x5564c,'alloc-reply'),(0x55668,'free-request'),(0x55a64,'deinit'),(0x554ac,'close'),
                (0x57034,'flip'),(0x57104,'lock'),(0x571d4,'unlock'),(0x4fc88,'demux'))})
            av15_dsp.MODULES['dmb.dll']=(DRIVER_SHA256,0x4a04,0x5c30,{})
            self.dsp15_missing['dmb.dll']=code
            self.dsp15_next=1<<60
            self.scan_next=3500000
            self.last_dmb=None

        def publish_frame(self):
            super().publish_frame()
            latest=next((e for e in reversed(self.micom.exchanges) if e.startswith(('b8 ','b9 ','ba '))),None)
            if latest and latest!=self.last_dmb:
                self.last_dmb=latest
                self.mark('virtual-av',latest[:30])
            if self.dsp15_missing and self.clock_ticks()>=self.scan_next and self.dsp15_scans<8:
                self.scan_next=self.clock_ticks()+1200000
                self.dsp15_scan()
    return Trace

def add_sound(path,target):
    """Control with a real AAC-LC PID, never mislabel AAC as BSAC."""
    import av
    from fractions import Fraction
    from gd13my_countdown import remove_dmb_access_unit_delimiters
    with av.open(str(path)) as src, av.open(str(target),'w',format='mpegts',
                                            options={'muxrate':'256000'}) as dst:
        source=src.streams.video[0]
        video=dst.add_stream_from_template(source)
        sound=dst.add_stream('aac',rate=48000)
        sound.layout='stereo'
        sound.bit_rate=32000
        packets=[]
        frames=0
        while frames<30*48000:
            frame=av.AudioFrame(format='fltp',layout='stereo',samples=1024)
            frame.sample_rate=48000
            frame.time_base=Fraction(1,48000)
            frame.pts=frames
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            packets.extend(sound.encode(frame))
            frames+=1024
        packets.extend(sound.encode())
        for packet in src.demux(source):
            if packet.dts is not None:
                packet.stream=video
                packets.append(packet)
        for packet in sorted(packets,key=lambda p:p.dts*p.time_base):
            dst.mux(packet)
    remove_dmb_access_unit_delimiters(target)
    def reference(file):
        with av.open(str(file)) as c:
            return [hashlib.sha256(b''.join(bytes(p)[j*p.line_size:j*p.line_size+p.width] for p in f.planes for j in range(p.height))).digest()
                    for f in c.decode(video=0)]
    expected=reference(path)
    if len(expected)!=300 or expected!=reference(target):
        raise ValueError('video mismatch')

def main(root):
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3:raise ValueError('scratch')
    root.mkdir()
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    ts=lab.BUILD/'gd13my-autonomous-stability/dmb-transport-paced/gd13my-dmb-reference.ts'
    bridge=lab.BUILD/'ti-codec-static/rom/dsp_bridge.dll'
    lib=lab.WORK/'astra35/read36f/libc6x.dll'
    if lab.file_hash(lib)!='8ebd51c93f7fb70f794f7d65c1791ba523a9e03b636ac6730a299bbd58de3a5c':raise ValueError('core')
    if lab.file_hash(ROM)!='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e':raise ValueError('ROM')
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    if lab.file_hash(ts)!='4cdda552e1acac246e3652d255795927bbcbc4d1427fb753a895a48699edbb95':
        raise ValueError('TS')
    if '--aac' in sys.argv[2:]:
        add_sound(ts,root/'control.ts')
        ts=root/'control.ts'
    print('TS',lab.file_hash(ts),flush=True)
    with lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=v.AppPartitionOverlay(m,a)
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        s=observe()(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
                root/'live',auto_calibrate=True,display_mode=2,virtual_camera=True,
                virtual_radio=True,virtual_dmb=True,dmb_transport=ts.read_bytes(),dmb_connected=True,
                assist_navi_start=True,assist_touch_calibration=True)
        s.start=monotonic()
        s.regs={}
        s.nshots=0
        s.trace_stock()
        s.root=root
        s.attach_dsp(Namespace(lib=lib,bridge=bridge,ticks=2000*32768))
        s.options.stock_tdmb=True
        s.options.surface=TvWrites(s)
        s.options.drop_fence=None
        s.stock_renderer=v.GuestGL(s,lab.NAV)
        try:
            print(s.run_window(1600)['stop'])
        finally:
            s.close_dsp()
            s.stock_renderer.close()
            (root/'uart').write_bytes(bytes(s.uart.output))
            print('transactions',len(s.options.transactions),s.options.transactions[-12:])
            print('transport',s.dmb[0x40].status(),s.dma.dmb_transfers)
if __name__=='__main__':
    main(Path(sys.argv[1]))
