"""Separate manual NAVI recovery check after the known missing Home button.
The original PC52 complete-map test and its failure are deliberately unchanged.
"""
from hashlib import sha256
import sys
from PIL import Image
from queue import SimpleQueue
from oasis90_fast import MapReturn93,EVENTS,MARK
from check89_live import ROOT
from check89_navikey import PARK,RESUME,screen,map_match,v
from check89_renderer import Home46
from check89_guest import main
from check93_status_session import Parked
from check93_status_report import ABSENT


def visible_hint(log):
    queue=SimpleQueue()
    observer=MapReturn93(queue)
    for entry in MARK.finditer(log):
        observer.observe(EVENTS[entry[0]])
    return [queue.get_nowait() for _ in range(queue.qsize())]


class Manual(Parked):
    def route_begin(self):
        super().route_begin()
        failed=ROOT/'mtls89renderStatus931/nav-incomplete-return.png'
        with Image.open(failed) as pic:
            self.missing=pic.convert('RGB')
        assert self.missing.size==(800,480) and sha256(self.missing.tobytes()).hexdigest()==ABSENT
        self.no_button_since=None
        self.manual_key=False

    def inspect_projection(self):
        super().inspect_projection()
        if (self.phase!='settings' or self.closing.is_set() or self.visit!=len(self.steps)-1
                or self.held_contact is not None):
            return
        pic=screen(self.last_frame)
        u=self.uart.output
        if pic is None or not map_match(pic,self.missing):
            self.no_button_since=None
            return
        assert not map_match(pic,self.full)
        now=self.clock_ticks()
        if self.no_button_since is None:
            self.no_button_since=now
        if now-self.no_button_since<2*v.GUEST_TICKS_PER_SECOND:
            return
        if b'O89 identity' not in u or b'O63 display' not in u:
            return
        assert u.count(PARK)==1 and not u.count(RESUME) and not self.manual_key
        assert self.phone_port.tls is self.owner89 and self.phone_port.focus==2
        assert visible_hint(u)==[('map_return93',True)]
        self.report_key('missing-manual-key')
        self.manual_key=True
        self.phase='return'
        assert self.navigation_ready and not self.menu_button.is_set() and self.menu_sent is None
        self.menu_button.set()

    def route_end(self):
        result=Home46.route_end(self)
        result['manual_key']=self.manual_key
        result['status_visits']=getattr(self,'visit',0)
        result['map_button_returned']=False
        result['notices']=visible_hint(self.uart.output)
        result['returned'] &= result['notices']==[('map_return93',True),('map_return93',False)]
        result['returned'] &= self.manual_key and result['status_visits']==len(self.steps)-1
        return result


if __name__=='__main__':
    number,=sys.argv[1:]
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('fresh isolated session number required')
    main('mtls89renderManual93'+number,'retire','stages',guest=Manual,home=True,renderer=52)
