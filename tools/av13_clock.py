"""Local observer only. Collect timings/counters, never USB payloads or LCD data."""
import json
from pathlib import Path
import runpy
import sys
from time import perf_counter, process_time
from av9_lcd import camera_number, lcd_pixels

MARKS = {
    b'E0 03 95 04': 'rx_on', b'E0 03 95 00': 'rx_off',
    b'Rear view status Message received': 'sys',
    b'ShowRearView ==> (1)': 'av', b'CheckVideoStatus START': 'check',
    b'CheckVideoStatus CreateFile_CAM1': 'open',
    b'CheckVideoStatus IOCTL_CAMERA_INIT_DECODER': 'init',
    b'CheckVideoStatus IOCTL_CAMERA_GET_STATE': 'signal',
    b'UpdateOverlay[DDOVER_SHOW]': 'overlay', b'ShowCameraInput START': 'show',
    b'ShowCameraInput REARVIEW_STATUS': 'status',
    b'projection yielded': 'yield', b'projection resumed': 'resume',
    b'FF10: closed': 'closed', b'FF10: first 800x480': 'decode',
    b'FF10: DD accepted': 'dd', b'FF10: GDI fallback': 'gdi',
}


def instrument(base):
    class Timing(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.trace13 = Path(self.output).with_suffix('.av13.jsonl')
            self.active13 = False
            self.until13 = 0
            original = self.micom.report_rear_view

            def signal(reverse_gear=False):
                active = reverse_gear
                if not active and not self.active13:
                    return original(active)
                self.active13 = bool(active)
                self.until13 = perf_counter()+100
                self.uart13 = len(self.uart.output)
                self.frames13 = set()
                self.post13 = 0
                self.dma13 = self.rear_camera.frames
                self.log13('on' if active else 'off')
                return original(active)
            self.micom.report_rear_view = signal
            self.log13('observer',pixels='P6')

        def log13(self,kind,**extra):
            import emulate_gd13my as em
            cam=self.rear_camera
            row=dict(event=kind,t=perf_counter(),cpu=process_time(),ticks=self.clock_ticks(),
                     rate=em.VIRTUAL_CPU_UNITS_PER_SECOND,uart=len(self.uart.output),
                     read=self.card.bytes_read,frames=cam.frames,irq=cam.completed_irqs,
                     rejected=cam.rejected,**extra)
            with self.trace13.open('a',encoding='ascii') as f:
                print(json.dumps(row),file=f)

        def poll_devices(self,cpu):
            if self.clock_units < self.next_poll_units:
                return super().poll_devices(cpu)
            super().poll_devices(cpu)
            if not self.until13 or perf_counter()>self.until13:
                return
            raw=self.uart.output
            if self.uart13<len(raw):
                events=[]
                for token,name in MARKS.items():
                    pos=raw.find(token,max(0,self.uart13-len(token)+1))
                    if pos>=0:
                        events.append((pos,name))
                self.uart13=len(raw)
                for pos,name in sorted(events):
                    self.log13(name,position=pos)
                    if name=='dd':
                        self.post13=2
            if self.dma13 is not None and self.rear_camera.frames>self.dma13:
                self.log13('capture')
                self.dma13=None

        def publish_frame(self):
            old=self.last_frame
            super().publish_frame()
            if (self.last_frame is old or self.last_frame is None or not self.until13
                    or perf_counter()>self.until13):
                return
            if self.active13 and len(self.frames13)<2:
                im=lcd_pixels(self.last_frame_size,self.last_frame)
                index=camera_number(im)
                if index is not None and index not in self.frames13:
                    self.frames13.add(index)
                    self.log13('lcd',number=index)
            elif not self.active13 and self.post13 and lcd_pixels(self.last_frame_size,self.last_frame).getbbox():
                self.post13-=1
                self.log13('changed')
    return Timing


if __name__=='__main__':
    import view_gd13my as v
    v.WindowedRun=instrument(v.WindowedRun)
    observer=Path(sys.argv.pop(1)).resolve(strict=True)
    sys.argv[0]=str(observer)
    runpy.run_path(str(observer),run_name='__main__')
