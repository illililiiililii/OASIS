"""Pre-map reverse diagnostic for the PC CE guest only. No firmware writes."""
import re
from time import monotonic


class Early:
    armed = cleared = False
    last_sample = 0
    serial_offset = 0
    active = None

    def __init__(self,before=False):
        self.before=before
        self.off=False
        self.prompt=False

    def accept_consent(self,g):
        if not self.prompt:
            print('consent visible',g.clock_ticks(),flush=True)
            self.prompt=True
        return not self.before or self.off

    def observe(self,g):
        ticks=g.clock_ticks()
        log=g.uart.output
        if ticks < 8000000: return
        if not self.armed and ticks>=8729920 and (g.consent or self.prompt):
            if g.navigation_ready: raise RuntimeError('missed pre-map interval')
            self.armed=ticks
            self.active=False
            g.micom.report_rear_view(True)
            print('gear R',ticks,flush=True)
        camera=g.rear_camera
        if self.armed and not self.cleared and ticks-self.armed>=738534:
            self.cleared=ticks
            g.save('early')
            g.micom.report_rear_view(False)
            print('gear clear',ticks, 'ready',g.navigation_ready,flush=True)
        now=monotonic()
        active=camera.started is not None
        if self.active and not active and self.cleared:
            self.off=ticks
            print('capture off',ticks,'before nav',not g.navigation_ready,flush=True)
            # Local phone-free boot only. Filter to the stock video/startup owners.
            for line in log[-24000:].splitlines()[-110:]:
                if re.search(rb'LibVideo|CBase|SysMag|LibSystem|MICOM->SYSTEM|CVideo|GWES|NAV[I]|timeout|WAIT_',line,re.I):
                    print('context',line[:108].decode('ascii','replace'),flush=True)
        if self.active!=active or now-self.last_sample>=3:
            self.active=active
            self.last_sample=now
            print('sample',ticks,active,camera.frames,len(g.micom.uart.input),len(log),g.micom.sequence,
                  log.count(b'CMAP::APP_AGREE_NAVI2CUBIS()'),g.navigation_ready,flush=True)
        # Only record a constrained set of display transitions from this phone-free boot.
        end=log.rfind(b'\n')
        if end>self.serial_offset:
            for row in log[self.serial_offset:end].splitlines():
                if re.search(rb'rear|reverse|camera|mode ACK|AGREE_NAVI|BackView',row,re.I):
                    print('view',ticks, row[:130].decode('ascii','replace'),flush=True)
            self.serial_offset=end+1
        if self.cleared and ticks-self.cleared>9500000 and not getattr(self,'snapshot',False):
            self.snapshot=True
            g.save('post')
        if self.cleared and ticks-self.cleared>11500000:
            g.closing.set()

    def verify(self,g):
        import json
        extents=g.extents.report()
        g.output.with_suffix('.extents.json').write_text(json.dumps(extents),encoding="ascii")
        if not (self.armed and self.cleared and self.off and g.navigation_ready and
                g.rear_camera.started is None and self.armed < self.cleared < self.off < g.ready_ticks
                and b'ShowRearView==> OFF' in g.uart.output and not any(g.stages[4:])):
            raise RuntimeError('unconfirmed independent pre-map release')
        print('release lag ms', (self.off-self.cleared)*1000//32768,flush=True)
