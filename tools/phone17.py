"""OASIS phone timing tags. Never log touch coordinates, text or media payloads."""
import sys
import os
import runpy
import phone16
import view_gd13my as v

if __name__=='__main__':
    import tkinter as tk
    from gd13my_usb_pc import PhonePort, VERSION_REQUEST
    from ingress17 import observe
    observe(PhonePort,VERSION_REQUEST)
    # Invoke the viewer's actual virtual reverse control, preserving its
    # enabled state and priority handling. No direct MICOM injection.
    class RearControl(tk.Checkbutton):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            if kwargs.get('text')=='후진 신호 (가상)':
                self.bind_all('<F11>',lambda e:self.invoke(),add='+')
    tk.Checkbutton=RearControl
    phone16.TOKENS += tuple(b'OASIS17 '+s for s in (
        b'UP sent', b'DOWN sent', b'packet', b'ACK sent', b'DD copy', b'DD accepted'))
    phone16.TOKENS += tuple(b'OASIS19 '+s for s in (
        b'window down', b'window up', b'route down', b'route up', b'reset'))
    v.WindowedRun=phone16.instrument(v.WindowedRun)
    if os.getenv('OASIS19_TOUCH') == 'fast':
        class Probe(v.WindowedRun):
            watching = False

            def use_usb_clock(self):
                super().use_usb_clock()
                # Only the disposable physical-phone viewer. No changes to
                # stock boot, the touch driver or the number/order of events.
                self.watching = True
                v.TOUCH_SAMPLE_TICKS = 328

            def submit_input(self, sample, ticks):
                if self.watching and sample != v.NAVIGATION_MENU_PACKET:
                    self.record16('spi_down' if sample[2] else 'spi_up',
                                  pending=self.touch.pending is not None, consumed=self.touch.consumed)
                super().submit_input(sample, ticks)
        v.WindowedRun = Probe
    sys.argv.pop(0)
    runpy.run_path(sys.argv[0],run_name='__main__')
