"""Physical-phone pre-auth observation on the exact, unprovisioned R14 menu install."""
import re
from oasis90_fast import metric, EVENTS


def checked_app():
    from check89_live import chain
    from check_a011_r14 import DRIVER, PIN
    journals, app = chain('a011r14-enhanced')
    if (not __debug__ or len(journals) != 4 or len(app) != 125
            or app.get(DRIVER) != bytes.fromhex(PIN)
            or any('i30-aare-' in name.casefold() for name in app)):
        raise ValueError('R14 설치본과 수신기를 확인하세요.')
    metric('R14 install-cold', journals[-1][1], 'receiver', PIN)
    return journals, app


MISSING = b'i30 CE TLS head unit certificate missing, unreadable or invalid.'


PAINTED = b'i30 native USB authentication screen painted.'
STOPPED = b'Android Auto projection listener stopped.'
MARKS = {k:v for k,v in EVENTS.items() if v in (
    'attach','tls','request','auth','frame','resume','yield','cleanup','version-failed',
    'retire','submit','release','goodbye','transfer','rejected','read','output')}
MARKS.update({MISSING:'missing', PAINTED:'painted', STOPPED:'stopped'})
SCAN = re.compile(b'|'.join(map(re.escape, MARKS)))
TAIL = max(map(len,MARKS))-1


# Product builds do not always print O61. A GOODBYE alone can precede
# listener cleanup, so a manual ticket needs a second, positive CE signal.
NORMAL_STOP = {
    ('attach','tls'):'tls', ('tls','request'):'request', ('request','auth'):'authorized',
    ('authorized','resume'):'authorized', ('authorized','frame'):'showing',
    ('showing','frame'):'showing', ('showing','resume'):'showing',
    ('showing','yield'):'showing', ('showing','goodbye'):'finishing',
    ('finishing','stopped'):'closed',
}


class InstalledProbe:
    """A failed pre-TLS attempt has no projection to emit O61 release."""
    observe_stop95 = False
    inspected14 = checked14 = 0
    phase14 = owner14 = reply14 = None

    def service_usb_test(self):
        super().service_usb_test()
        serial = self.uart.output
        if self.inspected14 == len(serial):
            return
        self.inspected14 = len(serial)
        phone = self.phone_port.phone
        for match in SCAN.finditer(serial, self.checked14):
            self.checked14 = match.end()
            event = MARKS[match.group()]
            if event == 'attach':
                self.phase14, self.owner14, self.reply14 = 'attach', phone, None
                continue
            valid = (phone is not None and phone is self.owner14 and phone.version_packet is not None
                     and self.projection is None and not phone.closed
                     and (self.reply14 is None or phone.version_packet is self.reply14))
            if event in ('missing', 'painted', 'stopped') or self.phase14 is not None:
                metric('R14 pre-auth', self.clock_ticks(), self.phase14, event, 'same reply', valid)
            if self.observe_stop95 and valid:
                phase = NORMAL_STOP.get((self.phase14,event))
                if phase is not None:
                    self.phase14, self.reply14 = phase, phone.version_packet
                    if phase == 'finishing':
                        self.messages.put(('usb','AA 종료 응답 확인  ·  USB 정리 대기'))
                    continue
            if event == 'missing':
                # CE can report the same configuration error twice. It is
                # never proof of paint, listener exit, or a fresh response.
                if valid and self.phase14 == 'missing':
                    continue
                if valid and self.phase14 == 'attach':
                    self.phase14, self.reply14 = 'missing', phone.version_packet
                    self.messages.put(('fault','실폰 버전 응답 확인  ·  설치본 인증서 미등록'))
                    continue
            if valid and event == 'painted' and self.phase14 == 'missing':
                self.phase14 = 'painted'
            elif valid and event == 'stopped' and self.phase14 == 'painted':
                self.phase14 = 'stopped'
            else:
                self.phase14 = self.owner14 = self.reply14 = None
        self.checked14 = max(self.checked14, len(serial)-TAIL)
        # Process the entire buffer first. A new attach in this batch
        # invalidates a listener stop, even if both refer to one device.
        if self.phase14 == 'closed':
            self.phase14 = self.owner14 = self.reply14 = None
            if self.session94 and self.park95_enabled and self.projection is None:
                self.session94 = False
                self.messages.put(('usb_session94',False))
                self.park95_observe('listener-closed95')
                self.messages.put(('usb','AA 종료 완료  ·  USB 반환 가능'))
                metric('R17 confirmed listener stop', self.clock_ticks())
        if self.phase14 == 'stopped':
            self.phase14 = self.owner14 = self.reply14 = None
            if self.session94 and self.park95_enabled and self.projection is None:
                # A ticket only enables a manual request. The panel still checks
                # the current owner, pending transfers, reverse and stale clicks.
                self.session94 = False
                self.messages.put(('usb_session94',False))
                self.park95_observe('unprovisioned14')
                metric('R14 unregistered listener closed', self.clock_ticks())
