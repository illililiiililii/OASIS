"""Run one unclaimed PC desktop on its own COW. No USB, speaker or user-window input."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
from queue import SimpleQueue
import sys
from threading import Event
from time import monotonic, process_time
from unittest.mock import patch

from emulate_gd13my import TIMER_HZ
from oasis90_drive import machine
from oasis90_input import TouchQueue
from oasis92_standby import IdleWait
from view_gd13my import ViewerMessages, navigation_consent_point


class NoSpeaker:
    def start(self): pass
    def ready(self): return True
    def write(self, data): pass
    def close(self): pass


class Compare:
    def __init__(self):
        self.begin = monotonic()
        self.ready = self.sample = None
        self.runs = []
        self.wait = IdleWait(TIMER_HZ)
        self.activity = self.wait.activity
        self.consent = False

    def after_poll(self, guest):
        now = monotonic()
        if now-self.begin > 740:
            raise TimeoutError('isolated desktop not ready')
        assert guest.phone_port.phone is None and not guest.phone_port.request.is_set()
        if not self.consent and guest.prompt:
            target = navigation_consent_point(guest.display,guest.uart.output)
            if target:
                guest.pointer.press(target,False)
                guest.pointer.release(target)
                self.consent = True
        if guest.closing.is_set() or not guest.navigation_ready:
            return
        assert self.consent
        if self.ready is None:
            self.ready = now
        if now-self.ready < 18:
            return
        paced = bool(len(self.runs)%2)
        if self.sample is None:
            self.sample = (now,process_time(),guest.clock_ticks(),guest.touch.consumed,guest.last_frame)
        if paced:
            self.wait.after_poll(guest)
        start,cpu,tick,contacts,frame = self.sample
        if now-start < 32:
            return
        dt = now-start
        assert contacts == guest.touch.consumed and not guest.phone_port.controller.connected
        item = dict(paced=paced,elapsed_s=round(dt,3),cpu_percent=round((process_time()-cpu)*100/dt,3),
                    guest_rate=round((guest.clock_ticks()-tick)/TIMER_HZ/dt,5),
                    touches=contacts,same_image=frame==guest.last_frame,
                    sha256=sha256(guest.last_frame).hexdigest())
        print('compare92',item,flush=True)
        self.runs.append(item)
        self.sample = None
        self.wait.active_until = None
        if len(self.runs)==4:
            guest.closing.set()


def check(name):
    if not __debug__ or not name.isascii() or not name.isdecimal():
        raise ValueError('numbered isolated desktop required')
    directory = Path(__file__).resolve().parents[2]/'Workspace/astra92'/('idle'+name)
    directory.mkdir(exist_ok=False)
    test = Compare()
    isolated_desktop('bt-ready',directory,test)
    assert len(test.runs)==4
    with (directory/'results.json').open('x') as out:
        json.dump(dict(ready_s=round(test.ready-test.begin,3),runs=test.runs),out,indent=2)


def isolated_desktop(edition,directory,test):
    if not __debug__ or edition not in ('bt-ready','bt-uyvy','bt-guide','bt-status'):
        raise ValueError('offline standby desktop required')
    closing = Event()
    with ExitStack() as stack:
        for entry in ('oasis92_standby.connect','oasis92_standby.receive_bt91',
                      'oasis90_fast.connect','oasis90_fast.receive_bt91'):
            stack.enter_context(patch(entry, side_effect=AssertionError('offline desktop only')))
        stack.enter_context(patch('oasis92_cores.companion',return_value=None))
        stack.enter_context(patch('i30_receiver.audio_win.WavePlayback',NoSpeaker))
        machine(edition,ViewerMessages(),TouchQueue(),Event(),closing,SimpleQueue(),directory,test)
    assert closing.is_set()


if __name__=='__main__':
    check(*sys.argv[1:])
