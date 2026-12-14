"""Virtual .061 panel only. Trigger once on the DMB scan worker's own UART."""
import json
from pathlib import Path

START = b'INC_TEPGFullScanProc  start && database reset'
FIRST = b'INC_TEPGFullScanProc ulFreq = '
END = b'INC_TEPGFullScanProc  complete'
REVERSE = b'[E0 03 95 04 00 0A 0A]'


def arm(base):
    import av8_sequence
    av8_sequence.EVENTS = av8_sequence.EVENTS[:2] + (
        (0xffffffff, 'reverse', True), (25500000, 'reverse', False))

    class Scan(base):
        scan_phase = 0

        def poll_devices(self, cpu):
            super().poll_devices(cpu)
            if self.step != 2 or self.clock_ticks() < 22000000:
                return
            raw = self.uart.output
            if self.scan_phase == 0:
                self.scan_offset = len(raw)
                self.pointer.put((400, 434, True))
                self.record('scan_touch')
                self.scan_phase = 1
            if self.scan_phase == 1 and self.clock_ticks() >= 22030000:
                self.pointer.put((400, 434, False))
                self.scan_phase = 2
            if self.scan_phase != 2:
                return
            if raw.find(FIRST, self.scan_offset) >= 0 or self.clock_ticks() >= 23300000:
                self.controls.put(('reverse', True))
                self.step += 1
                self.record('queued', key='reverse', pressed=True)
                self.scan_phase = 3
    return Scan


def window(raw, touch, queued, off):
    if not 0 <= touch < queued < off <= len(raw):
        raise ValueError('Invalid log positions')
    start = raw.find(START, touch, queued)
    first = raw.find(FIRST, touch, queued)
    rx = raw.find(REVERSE, queued, off)
    end = raw.find(END, touch)
    if not touch <= start < first < queued <= rx < end or raw.count(START, touch, end) != 1:
        raise ValueError('Reverse not received during a single observed scan')
    return dict(start=start, first=first, queued=queued, received=rx, end=end,
                subsequent_tunes=raw.count(FIRST, rx, end))


def verify(folder):
    from verify_av9_lcd import verify as lcd
    serial, = folder.glob('*.serial.log')
    trace, = folder.glob('*.av8.jsonl')
    events = list(map(json.loads, trace.read_bytes().splitlines()))
    touch, = [r['uart'] for r in events if r['kind'] == 'scan_touch']
    on, off = [r['uart'] for r in events if r['kind'] == 'queued' and r['key'] == 'reverse']
    result = lcd(folder)
    scan = window(serial.read_bytes(), touch, on, off)
    scan['lcd_offsets'] = [e['uart'] for e in events if e['kind'] == 'scanout']
    if not scan['subsequent_tunes'] or not all(scan['received'] < u < scan['end']
                                               for u in scan['lcd_offsets']):
        raise ValueError('LCD overlap not proven')
    result['scan'] = scan
    return result


if __name__ == '__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
