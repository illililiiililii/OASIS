"""OASIS isolated owner cycling. No physical camera, display, mic or USB reset."""
import json
import os
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep

from oasis27_phone import Device, LAB, p


class Cycling(Device):
    grace = True

    def WaitForSingleObject(self, handle, ms, *rest):
        if handle != 0x1919:
            return super().WaitForSingleObject(handle, ms, *rest)
        now = self.GetTickCount()
        if self.camera_active:
            if now >= self.restore_due:
                self.camera_active = False
                self.hides -= 1
                self.restore_at = self.projected
                self.release_ms = now
                self.timeline.append((now, 'restore'))
        elif now > 35000:
            return 0
        elif self.projected > getattr(self, 'restore_at', 0) and now >= getattr(self, 'release_ms', 0) + 900:
            if not self.hides:
                return 0
            self.camera_active = True
            self.restore_due = now + 700
            self.timeline.append((now, 'hide'))
        return 258


def observe(backend, port, session_address):
    start = monotonic()
    transitions = []
    address_transitions = []
    mode = 'absent'
    while monotonic() - start < 45:
        rows = [d for d in backend.devices() if d.port == port]
        if len(rows) > 1 or any(d.mass_storage for d in rows):
            raise ValueError('ambiguous or storage port')
        mode = 'absent'
        address_state = 'unavailable'
        if rows:
            d, = rows
            mode = {p.Samsung:'normal', p.Accessory:'aoa'}.get((d.vendor, d.product))
            if mode is None:
                raise ValueError('unexpected device on observed port')
            if mode == 'aoa' and session_address is not None and d.address is not None:
                address_state = 'same' if d.address == session_address else 'different'
        elapsed = round(monotonic() - start, 2)
        if not transitions or transitions[-1][1] != mode:
            transitions.append((elapsed, mode))
        if not address_transitions or address_transitions[-1][1] != address_state:
            address_transitions.append((elapsed, address_state))
        if mode == 'normal':
            break
        sleep(1)
    print(json.dumps(dict(post_close=transitions, aoa_address=address_transitions,
                          seconds=round(monotonic()-start, 2))), flush=True)
    return mode == 'normal'


def trial_and_close(guest, link):
    try:
        result = guest.trial(link)
    except BaseException as trial_error:
        try:
            link.close()
        except BaseException as close_error:
            print(json.dumps({'event': 'host_close_after_trial_exception',
                              'host_close': getattr(link.device, 'close_status', None),
                              'close_error_type': type(close_error).__name__}), flush=True)
            raise trial_error from close_error
        # Preserve close evidence even when the guest trial cannot return a row.
        print(json.dumps({'event': 'host_close_after_trial_exception',
                          'host_close': getattr(link.device, 'close_status', None)}), flush=True)
        raise
    link.close()
    result['host_close'] = getattr(link.device, 'close_status', None)
    return result


def main():
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument('--resume-aoa', action='store_true')
    cli.add_argument('--return29', action='store_true')
    args = cli.parse_args()
    resume = args.resume_aoa
    p.DLL = LAB/'grace27-worker/i30usb.dll'
    pin = '01be8c5cb4e2e31090d00d98c00724f91242c15097e990ebf672abde0b13ba44'
    if args.return29:
        p.DLL = p.WORK/'oasis29/return29-worker/i30usb.dll'
        pin = 'e22f329510b02675eb9a0b364cc954bb397637eb9810e3c3fc050514e8f01cd4'
    if not __debug__ or sha256(p.DLL.read_bytes()).hexdigest() != pin:
        raise ValueError('require grace27 worker')
    p.ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    files = p.bench_files()
    backend = p.PyUsb(p.libusb_path())
    for i in range(10):
        guest = Cycling(files, 3)
        count = guest.hides = 10 if i == 0 and not resume else 1
        link = p.acquire(backend, '1-1', not (resume and i == 0))
        session_address = link.device.address
        # No device identifiers, payload, or authentication material.
        result = trial_and_close(guest, link)
        result['host_interface'] = dict(transport=link.transport, configuration=link.configuration,
                                        interface=link.interface_number, input=link.input_endpoint,
                                        output=link.output_endpoint)
        events = [(ms, tag) for ms, tag in guest.timeline if tag in ('hide','restore','present')]
        markers = [(ms, 'yield' if 'projection yielded' in t else 'resume') for ms, t in guest.timeline
                   if 'projection yielded' in t or 'projection resumed' in t]
        print(json.dumps(dict(session=i+1, events=events, markers=markers, control=[(ms, tag.strip()) for ms, tag in guest.timeline if tag.startswith('OASIS16 ')], tail=guest.trace[-4:], **result)), flush=True)
        tags = [tag for _, tag in events]
        pattern = ['present'] + ['hide','restore','present']*count
        distinct = [tag for j, tag in enumerate(tags) if not j or tag != tags[j-1]]
        if not (result['authenticated'] and result['retired'] and not result['error']
                and (not result['worker_created'] or result['worker_exited']) and distinct == pattern):
            raise SystemExit(1)
        del guest
        if not observe(backend, '1-1', session_address):
            raise SystemExit(2)


if __name__ == '__main__':
    main()
