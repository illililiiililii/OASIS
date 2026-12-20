"""OASIS private lab. Real Samsung, OEM-installed bytes, no DSP host backend."""
import sys
import os
import json
import hashlib
from pathlib import Path
from queue import SimpleQueue
from threading import Event
from time import monotonic
from tempfile import TemporaryDirectory
from oasis32_view import ROM,lab,installed,seed
from oasis_live_phone import Samsung,v,AUTH
from oasis40_package import DRIVER, FOLLOW, FOLLOW_ROOT
from gd13my_guest_clock import install_test_filetime
class PhoneRun(v.NativeMenuVideoRun):
    native_menu_touch=(399,401)
    bound=False
    def observe_driver(self,cpu,lr):
        if self.bound or lr%4096!=0x924:return
        from gd13my_arm import translate
        from unicorn import UC_HOOK_CODE
        def val(addr,size=4):
            m=translate(cpu,addr)
            if m and m.physical and self.contains_ram(m.physical,size):
                return int.from_bytes(cpu.mem_read(m.physical,size),'little')
            return None
        if val(lr,8)!=0xe893000ce28f304c:return
        self.bound=True
        base=lr-0x3924
        print("NAL observer bound",flush=True)
        counts={}
        self.counts=counts
        from oasis42_observe import Resources
        self.resources=Resources(cpu,base,self.observed_pe,self.clock_ticks)
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_R8
        def cb(cpu,pc,size,k):
            n=counts[k]=counts.get(k,0)+1
            if k in (0x77e8,0x7838,0x83fc):
                if k==0x83fc and cpu.reg_read(UC_ARM_REG_R0):
                    print('picture-ready',self.clock_ticks(),self.cycles,flush=True)
                    self.ready=True
                elif k!=0x83fc:
                    print('focus-loss' if k==0x77e8 else 'loss-result',self.clock_ticks(),int(k==0x7838 and bool(cpu.reg_read(UC_ARM_REG_R0))),self.metrics.stats['read_bytes'],self.resources.sample(),flush=True)
            elif k==0xa100:
                ch,typ,flen=cpu.reg_read(UC_ARM_REG_R3),cpu.reg_read(UC_ARM_REG_R0+4),cpu.reg_read(UC_ARM_REG_R0)
                print('rxmeta',self.clock_ticks(),ch,typ,flen,round(monotonic()-self.start_wall,3),self.metrics.stats['read_bytes'],flush=True)
                if ch==0 and typ==18 and flen==4:
                    ptr=cpu.reg_read(UC_ARM_REG_R8)
                    if val(ptr+2,1)==8 and val(ptr+3,1) in (1,2,3,4):
                        print('focus-request',self.clock_ticks(),val(ptr+3,1),flush=True)
                if ch==4 and typ==0 and flen>=10:
                    self.last_music=self.clock_ticks()
                    # Only differences of the AAP presentation clock. Never inspect PCM.
                    ptr=cpu.reg_read(UC_ARM_REG_R8)
                    octets=[val(ptr+2+i,1) for i in range(8)]
                    if None not in octets:
                        stamp=int.from_bytes(bytes(octets),'big')
                        if self.pts is not None:
                            print('pts-step',stamp-self.pts,flush=True)
                        self.pts=stamp
                elif ch==4 and typ in (32769,32770):
                    self.pts=None
            elif k==0x6978:
                print('rejected',self.clock_ticks(),*[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)],flush=True)
            elif k==0x7f2c:
                if n<=4 or n%50==0:print('pcm offered',self.clock_ticks(),n,flush=True)
            elif k==0x65ec:
                # Attempt count only. Do not look at payload bytes.
                if n<=4 or not n%50: print('video push',self.clock_ticks(),n,flush=True)
            elif k==0x706c:
                # Only the action kind. Never record AA text or coordinates.
                self.pending_action=cpu.reg_read(UC_ARM_REG_R1)
                print('input-request',self.clock_ticks(),n,self.pending_action,flush=True)
            elif k==0x71cc:
                print('input-sent',self.clock_ticks(),n,self.pending_action,flush=True)
            elif k==0x6ffc:
                print('RESET',self.clock_ticks(),n,flush=True)
            else:
                print('DECODE_ERROR',self.clock_ticks(),hex(k),flush=True)
        for k in (0x77e8,0x7838,0x83fc,0xa100,0x65ec,0x6ffc,0x6978,0x7f2c,0x5f68,0x706c,0x71cc):
            cpu.hook_add(UC_HOOK_CODE,cb,k,begin=base+k,end=base+k)
    first=None
    lastshot=0
    ready=True
    cycles=0
    baseline_calls=0
    baseline_wave=0
    baseline=0
    last_music=0
    pts=None
    auto=True
    rtime=None
    def flush_serial(self):
        self.uart.drain_diagnostics()
    def inspect_projection(self):
        self.next_frame_time=monotonic()+.18
    def publish_frame(self):
        super().publish_frame()
        u=self.uart.output
        if len(u)>getattr(self,"logged",0):
            pos=getattr(self,"logged",0)
            end=u.rfind(b'\n',pos)
            if end>=pos:
                for line in bytes(u[pos:end]).splitlines():
                    if b'I30_AA_DIAG event=' in line:
                        print('state',self.clock_ticks(),line.split(b'event=')[1].split()[0][:86].decode('ascii','replace'),flush=True)
                    if line.startswith((b'i30 CE ',b'OASIS',b'R15:')) and len(line)<105 and not any(t in line.lower() for t in (b'serial',b'address',b'fingerprint',b'identifier',b'sha-256')):
                        print('trace',self.clock_ticks(),line.decode('ascii','replace'),flush=True)
                self.logged=end+1
        now=monotonic()
        if v.FIRST_FRAME in u and self.first is None:
            self.first=now
            print("first-frame-wall",now-self.start_wall,flush=True)
        if b'OASIS authenticated GOODBYE reply.' in u and v.MANUAL_DESTROYED in u and v.LISTENER_STOPPED in u:
            if not getattr(self,'returned_at',None):
                self.returned_at=now
                print('peer goodbye and local release',flush=True)
            if now-self.returned_at > (240 if self.panel_check else 22):
                self.closing.set()
        control=FOLLOW_ROOT.joinpath('action42.txt')
        c=getattr(self,'counts',{})
        nz=c.get(('nz',1208434696),0)
        tick=self.clock_ticks()
        wave=c.get(('wave',(44100,2,16)),0)
        active=(wave>self.baseline_wave and c.get(0x7f2c,0)>self.baseline_calls) if self.wodm else (
            nz >= self.baseline + (8320 if self.early else 66560) and
            c.get(0x7f2c,0) >= self.baseline_calls + (2 if self.early else 6))
        if (self.first and self.auto and self.ready and self.cycles < 5 and self.rtime is None
                and active and tick-self.last_music < 32768):
            self.cycles+=1
            self.ready=False
            self.rtime=tick
            self.micom.report_rear_view(True)
            print('issued rear',tick,self.cycles,nz,self.metrics.stats,self.resources.sample(),flush=True)
        if self.rtime is not None and (tick-self.rtime)>=3*32768:
            self.rtime=None
            self.baseline=nz
            self.baseline_wave=wave
            self.baseline_calls=c.get(0x7f2c,0)
            self.micom.report_rear_view(False)
            print('issued clear',tick,self.cycles,nz,self.metrics.stats,self.resources.sample(),flush=True)
        if control.exists():
            op=control.read_text(encoding='ascii').strip()
            control.unlink()
            if op=='end': self.closing.set()
            elif op in ('radio','media','phone','dmb'):
                for down in (True,False): self.micom.panel_source(op,down)
            elif op=='nav': self.micom.request_display('navigation')
            elif op=='hold': self.auto=False
            elif op=='arm': self.auto=True
            elif op in ('rear','clear'): self.micom.report_rear_view(op=='rear')
            elif self.projection_tap_sent and op.startswith('tap '):
                x,y=map(int,op.split()[1:])
                assert 0<=x<800 and 0<=y<480
                self.tap(x,y)
            if op: print('issued',op.split()[0],self.clock_ticks(),flush=True)
        if now-self.lastshot>1.5:
            from PIL import Image
            report,frame=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
            if frame and len(frame)>=1152000:
                dest=FOLLOW_ROOT.joinpath('current42.png')
                f=dest.with_suffix('.tmp')
                Image.frombytes("RGB",(800,480),bytes(frame[-1152000:])).save(f,format='PNG')
                try:
                    f.replace(dest)
                except PermissionError:
                    print("capture busy; keep projection", flush=True)
                self.lastshot=now
        if now>=self.check:
            self.check=now+8
            state=dict(t=round(now-self.start_wall),tick=self.clock_ticks(),menu=self.projection_tap_sent,
                       tls=AUTH in u,first=self.first is not None,release=v.DISPLAY_RELEASED in u)
            if self.first is not None:
                report,frame=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
                if frame:
                    state['lcd']=hashlib.sha256(bytes(frame)).hexdigest()[:16]
            state['usb_connected']=bool(self.phone_port.controller.connected)
            state['status_start']=b'i30 CE' in u
            state["chain"]=u.count(b"DirectDraw UYVY output presented")
            state["error"]=u.count(b"DirectDraw output yielded")
            state['stats']=self.resources.sample() if hasattr(self,'resources') else None
            state['bulk']=dict(self.metrics.stats)
            state['cycles']=self.cycles
            if self.first:print("counts",getattr(self,"counts",{}),flush=True)
            print(json.dumps(state),flush=True)
            with FOLLOW_ROOT.joinpath('state42.jsonl').open('a') as log:
                print(json.dumps(state),file=log)

        if (self.first is not None and now-self.first>2700) or now-self.start_wall>3300:
            self.closing.set()
def main():
    if sys.argv[1:] not in (['--samsung'], ['--samsung','--early'], ['--samsung','--wodm'], ['--samsung','--soak']):
        raise ValueError('Requires the approved PC phone trial on port 1-1')
    if (FOLLOW_ROOT/'action42.txt').exists() or (FOLLOW_ROOT/'current42.png').exists():
        raise ValueError('Active or unfinished lab session')
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3:raise ValueError('scratch')
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    journals=installed(a009=True,service=True)
    assert lab.file_hash(ROM)=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    with (lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a,
          TemporaryDirectory(dir=lab.WORK/'astra42') as t):
        image=v.AppPartitionOverlay(m,a)
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        card.initial_sectors=seed(image,journals,True,True,a009=True,dd_chain=True,service=True)
        print('OEM A009 installed trio verified before and after RAM-only credentials and preferences',flush=True)
        phone=Samsung()
        from oasis42_observe import Bulk
        metrics=Bulk(phone)
        def label(status):
            if '접근' in status or '-3' in status:print('USB_ACCESS',flush=True)
            if '오류' in status:print('USB_ERROR',flush=True)
        phone.status=label
        try:
            machine=PhoneRun(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
                Path(t)/'live',phone_port=phone,auto_calibrate=True,display_mode=2,usb_clock_units=64000000,
                virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,
                assist_navi_start=True,assist_touch_calibration=True)
            machine.early='--early' in sys.argv
            machine.wodm='--wodm' in sys.argv
            machine.panel_check='--soak' in sys.argv
            machine.auto=not machine.panel_check
            machine.metrics=metrics
            machine.start_wall=monotonic()
            # Decode the verified reference for observer call sites only.
            import pefile
            ref=(FOLLOW_ROOT/'candidate-worker/i30usb.dll').read_bytes()
            assert hashlib.sha256(ref).hexdigest()==FOLLOW[DRIVER]
            machine.observed_pe=pefile.PE(data=ref).get_memory_mapped_image()
            machine.capture_ddraw=True
            from gd13my_guest_audio import MCBSP_RATE, GuestWaveTap
            class Counts:
                handles={}
                def open_stream(self,h,device,fmt,bits):
                    self.handles[h]=(fmt.rate,fmt.channels,bits)
                def has_stream(self,h):return h in self.handles
                def control(self,device,h,msg,value):
                    if msg==6:self.handles.pop(h,None)
                def unsupported_format(self):pass
                def push(self,h,data):
                    if not machine.first or not any(data):return
                    d=getattr(machine,'counts',{})
                    k=('wave',self.handles[h])
                    d[k]=d.get(k,0)+1
            machine.wave_counter = GuestWaveTap(machine,Counts())
            assert machine.dma.playback_clock is None
            def receive_dma(port,data):
                if not machine.first: return
                d=getattr(machine,'counts',{})
                k=('dma',port)
                d[k]=d.get(k,0)+len(data)
                if any(data):
                    k=('nz',port)
                    d[k]=d.get(k,0)+len(data)
            machine.dma.playback_sink=receive_dma
            machine.dma.playback_clock=(v.GUEST_TICKS_PER_SECOND,MCBSP_RATE)
            machine.check=0
            install_test_filetime(machine, guest_hz=v.GUEST_TICKS_PER_SECOND, observer=machine.observe_driver)
            machine.stock_renderer=v.GuestGL(machine,lab.NAV)
            try:
                result=machine.run_window(3400)
                print(result['stop'],getattr(machine,'counts',{}))
            finally:
                machine.stock_renderer.close()
                if hasattr(machine,'resources'):print('last-stats',machine.resources.sample(),flush=True)
                print('final',dict(auth=AUTH in machine.uart.output, goodbye=b'OASIS authenticated GOODBYE reply.' in machine.uart.output,manual_closed=v.MANUAL_DESTROYED in machine.uart.output,listener_closed=v.LISTENER_STOPPED in machine.uart.output))
        finally:
            phone.shutdown()
            FOLLOW_ROOT.joinpath('current42.png').unlink(missing_ok=True)
if __name__=='__main__':
    main()
