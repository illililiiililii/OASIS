"""Time real MICOM screen requests in a separate PC50 COW, never a user's window."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from time import monotonic, process_time

from PIL import Image
from check92_idle import isolated_desktop, navigation_consent_point, IdleWait, TIMER_HZ
from view_gd13my import NAVIGATION_MENU_ACK

STEPS = ('home','radio','menu','position','radio','menu','position')
EVENTS = (NAVIGATION_MENU_ACK,b'CShotMngr::ShotChange start',b'CShotMngr::ShotChange takes',
          b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME radio snapshot received',b'NaviProcess2Top')
WATCH = re.compile(b'|'.join(map(re.escape,EVENTS)))
OVERLAP = max(map(len,EVENTS))-1


# Home, FM and navigation body hashes were collected from separate, manually
# operated PC50 frames. The map toolbar was identical in both position views.
BODY = {
    'home':'b0ec3a3040101a73bd578fe3493349b68393f28e1b7dd664bab36745e1b65c3e',
    'radio':'e5435e66e4bd426936e1ac3f3725054874160536d054b89820cd200648190469',
    'menu':'42a6a8367a2ffe5c237856b171857575da59e9ac0f068420ed75e2205a644257',
}
TOOLBAR = 'bffb35f732f774c1f5ffae527ceb5bece0f838c8414429ca2b475062b7040d88'
HEADER = b'P6\n800 480\n255\n'


def view(frame):
    if not frame or not frame.startswith(HEADER) or len(frame)!=1152015:
        return None
    pixels=memoryview(frame)[len(HEADER):]
    body=sha256(pixels[80*2400:]).hexdigest()
    for label,wanted in BODY.items():
        if body==wanted:
            return label
    if sha256(pixels[420*2400:]).hexdigest()==TOOLBAR:
        return 'position'
    return None


class Panel:
    def __init__(self):
        self.begin = monotonic()
        self.wait = IdleWait(TIMER_HZ)
        self.activity = self.wait.activity
        self.ready = None
        self.consent = False
        self.runs = []
        self.images = []

    def start(self, guest, now, tick):
        name = STEPS[len(self.runs)]
        self.start_time,self.tick = now,tick
        self.last_change = now
        self.frame = guest.last_frame
        self.serial = self.cursor = len(guest.uart.output)
        self.cpu = process_time()
        self.row = dict(name=name,events=[],frames=0,uart_before=len(guest.micom.uart.input))
        self.visible = None
        self.runs.append(self.row)
        if name=='home':
            return
        assert guest.controls.empty() and not guest.menu_button.is_set() and guest.menu_sent is None
        self.activity.set()
        self.command(guest,name)

    def command(self,guest,name):
        if name=='menu':
            guest.menu_button.set()
        else:
            guest.controls.put(('radio-band',129) if name=='radio' else name)

    def after_poll(self, guest):
        now = monotonic()
        if now-self.begin>810:
            raise TimeoutError('offline panel incomplete')
        assert guest.phone_port.phone is None and not guest.phone_port.request.is_set()
        assert not guest.phone_port.controller.connected
        if not self.consent and guest.prompt:
            contact = navigation_consent_point(guest.display,guest.uart.output)
            if contact:
                guest.pointer.press(contact,False)
                guest.pointer.release(contact)
                self.consent = True
        if guest.closing.is_set() or not guest.navigation_ready:
            return
        tick = guest.clock_ticks()
        if self.ready is None:
            assert self.consent
            self.ready = now
            self.start(guest,now,tick)
            return
        row = self.row
        elapsed = now-self.start_time
        guest_s = (tick-self.tick)/TIMER_HZ
        stamp = [round(elapsed*1000,3),tick-self.tick]
        if ('consumed' not in row and row['name']!='home' and
                guest.controls.empty() and not guest.menu_button.is_set()):
            row['consumed'] = stamp
            row['uart_queued'] = len(guest.micom.uart.input)
        if 'consumed' in row and 'uart_empty' not in row and not guest.micom.uart.input:
            row['uart_empty'] = stamp
        data = guest.uart.output
        if self.serial!=len(data):
            self.serial = len(data)
            for m in WATCH.finditer(data,self.cursor):
                row['events'].append([EVENTS.index(m.group()),*stamp])
                self.cursor=m.end()
            self.cursor=max(self.cursor,len(data)-OVERLAP)
        if self.frame is not guest.last_frame:
            self.frame = guest.last_frame
            self.last_change = now
            row.setdefault('first',stamp)
            row['latest'] = stamp
            row['frames'] += 1
            self.visible = view(self.frame)
            if self.visible==row['name']:
                row.setdefault('target',stamp)
        home = row['name']=='home'
        if elapsed > 85:
            raise TimeoutError(('waiting for panel',row))
        if (self.visible!=row['name'] or guest_s < (42 if home else 12) or elapsed < (15 if home else 9) or
                now-self.last_change<.6 or guest.menu_sent is not None or not guest.controls.empty()):
            self.wait.after_poll(guest)
            return
        assert 'target' in row and 'first' in row
        assert home or 'uart_empty' in row
        assert not home or b'I30_HOME enter' in data
        assert row['name']!='menu' or any(i==0 for i,_,_ in row['events'])
        assert view(self.frame)==row['name']
        self.images.append(self.frame)
        row.update(elapsed_s=round(elapsed,4),rate=round(guest_s/elapsed,5),
                   cpu_s=round(process_time()-self.cpu,4),sha256=sha256(self.frame).hexdigest())
        print('panel92',row,flush=True)
        if len(self.runs)==len(STEPS):
            self.boot = dict(guest.boot_timings)
            guest.closing.set()
        else:
            self.start(guest,monotonic(),guest.clock_ticks())


def check(name, *, panel_cls=Panel, edition='bt-uyvy'):
    if not __debug__ or not name.isascii() or not name.isdecimal():
        raise ValueError('numbered offline test only')
    directory = Path(__file__).resolve().parents[2]/'Workspace/astra92'/('panel'+name)
    directory.mkdir(exist_ok=False)
    test = panel_cls()
    isolated_desktop(edition,directory,test)
    assert len(test.images)==len(STEPS)
    for i,(label,raw) in enumerate(zip(STEPS,test.images,strict=True)):
        with Image.open(BytesIO(raw)) as img:
            img.save(directory/f'{i}-{label}.png')
    with (directory/'results.json').open('x') as out:
        json.dump(dict(ready_s=round(test.ready-test.begin,3),boot=test.boot,runs=test.runs,
                       events=[word.decode() for word in EVENTS]),out,indent=2)


if __name__=='__main__':
    check(*sys.argv[1:])
