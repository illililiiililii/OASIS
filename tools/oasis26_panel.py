"""Test-only virtual .061 panel sequence on the isolated OASIS viewer."""
import json
from time import monotonic
from pathlib import Path
from av9_lcd import camera_number, lcd_pixels


def observe(base, *, radio_home=False):
    class Panel(base):
        index=0
        samples=()
        schedule=((12000000,'agree'),(12040000,'up'),(24000000,'pre'),
                  (24500000,'rear'),(34500000,'release'),(41000000,'post'))

        if radio_home:
            schedule=schedule[:2]+((19500000,'radio'),(19540000,'radio_up'),
                                   (24200000,'fm'),(24500000,'clock'),(28200000,'home'))

        def mark(self, event, **meta):
            with Path(self.output).with_suffix('.panel26.jsonl').open('a') as f:
                print(json.dumps(dict(ticks=self.clock_ticks(),host=monotonic(),event=event,**meta)),file=f)

        def poll_devices(self,cpu):
            super().poll_devices(cpu)
            if self.controls is None or self.index>=len(self.schedule):
                return
            tick,kind=self.schedule[self.index]
            if self.clock_ticks()<tick:
                return
            if kind=='agree':
                from verify_gd13my_oem_media import navigation_consent_point
                point=navigation_consent_point(self.display,self.uart.output)
                if not point:
                    self.mark('missing consent')
                    self.index=len(self.schedule)
                    return
                self.consent=point
                self.pointer.put((*point,True))
            elif kind=='up':
                self.pointer.put((*self.consent,False))
            elif kind in ('radio','radio_up'):
                self.controls.put(('radio',kind=='radio'))
            elif kind=='clock':
                self.controls.put('clock_short')
            elif kind in ('pre','post','fm','home'):
                lcd_pixels(self.last_frame_size,self.last_frame).save(
                    Path(self.output).with_suffix('.'+kind+'.png'))
            else:
                self.controls.put(('reverse',kind=='rear'))
            self.index+=1
            self.mark(kind)

        def publish_frame(self):
            old=self.last_frame
            super().publish_frame()
            if not radio_home and self.index==4 and self.last_frame is not old and len(self.samples)<2:
                frame=lcd_pixels(self.last_frame_size,self.last_frame)
                n=camera_number(frame)
                if n is not None and n not in self.samples:
                    self.samples+=(n,)
                    self.mark('LCD',number=n)
                    frame.save(Path(self.output).with_suffix(f'.sample{len(self.samples)}.png'))
    return Panel
