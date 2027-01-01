"""Opt-in real handset test from WinCE menu journals, with no host UI input."""
from pathlib import Path
from queue import SimpleQueue
from threading import Thread, Event
from hashlib import sha256
import sys
import time

from oasis90_drive import machine, R14_TEST, WORK
from oasis90_input import TouchQueue
from gd13my_display import scanout_png


def run():
    if not __debug__ or sys.argv[1:] != ['--interactive-samsung']:
        raise ValueError('explicit supervised Samsung trial required')
    path = WORK.parent.parent / 'astra92' / ('r14-usb-' + time.strftime('%Y%m%d-%H%M%S'))
    if path.resolve() != path:
        raise ValueError('local trial directory only')
    path.mkdir()
    print('local frames',path.name,flush=True)
    closing, menu = Event(), Event()
    messages, panel, touch = SimpleQueue(), SimpleQueue(), TouchQueue()

    def launch():
        try:
            machine(R14_TEST, messages, touch, menu, closing, panel, path)
        finally:
            messages.put(('exit',None))

    def read():
        for cmd in sys.stdin:
            messages.put(('command',cmd.strip()))
            if cmd.strip()=='quit':
                return
        messages.put(('command','quit'))

    guest = Thread(target=launch)
    guest.start()
    Thread(target=read,daemon=True).start()
    frame = claim = ticket = None
    claimed = projected = busy = False
    number = 0
    try:
        while True:
            kind, data = messages.get()
            if kind=='exit':
                break
            if kind=='frame':
                frame = data[0]
                continue
            if kind=='standby':
                claim = data
                claimed = claim is None
                print('claimed',claimed)
            elif kind=='usb_session94':
                busy = data
            elif kind=='park95':
                ticket = data
                print('return available',ticket is not None)
            elif kind=='projection_active':
                projected = data
            elif kind in ('consent','navigation_ready','park95_done','fault','menu','usb'):
                if kind=='usb' and '버전 응답 수신' in data:
                    data='validated real phone version response'
                print(kind,data)
            elif kind=='command':
                parts = data.split()
                if data=='quit':
                    break
                if data=='snapshot' and frame and len(frame)==1152015 and frame.startswith(b'P6\n800 480\n255\n'):
                    number+=1
                    target=path/f'lcd{number}.png'
                    raw=scanout_png(800,480,frame)
                    with target.open('xb') as out:
                        out.write(raw)
                    print(target.name,sha256(raw).hexdigest())
                elif data=='claim' and not claimed and claim:
                    claim()
                    claim=None
                elif data=='usb' and claimed and not projected and not busy:
                    panel.put('usb')
                elif data=='return' and claimed and ticket and not projected and not busy:
                    panel.put(('park95',ticket))
                elif data=='menu' and frame:
                    menu.set()
                elif len(parts)==3 and parts[0]=='tap' and frame and all(v.isdecimal() for v in parts[1:]):
                    x,y=map(int,parts[1:])
                    if 0<=x<800 and 0<=y<480:
                        touch.press((x,y),projected)
                        touch.release((x,y))
                else:
                    print('not ready')
    finally:
        closing.set()
        guest.join()


if __name__=='__main__':
    run()
