"""OASIS isolated owner cycling. No physical camera, display, mic or USB reset."""
import json
import os
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep

from i30_receiver.transport import TransportError
from i30_receiver.usb_winusb import ERROR_SEM_TIMEOUT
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


def observe(backend, port, session_address, *, after_out_timeout=False):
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
    row = dict(post_close=transitions, aoa_address=address_transitions,
               seconds=round(monotonic()-start, 2))
    if after_out_timeout:
        row['event'] = 'post_close_after_out_timeout'
    print(json.dumps(row), flush=True)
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
    try:
        link.close()
    except (OSError, TransportError) as close_error:
        result['host_close_error_type'] = type(close_error).__name__
    status = result['host_close'] = getattr(link.device, 'close_status', None)
    if 'host_close_error_type' in result or (
        status is not None and (status.get('winusb_free') is False or status.get('file_close') is False)
    ):
        result['host_close_failed'] = True
    return result


def run_cycles(backend, files, *, resume, observe_failed_out):
    port = '1-1'
    for i in range(10):
        guest = Cycling(files, 3)
        count = guest.hides = 10 if i == 0 and not resume else 1
        try:
            link = p.acquire(backend, port, not (resume and i == 0))
        except TransportError as error:
            print(json.dumps(dict(event='host_acquire_failed', session=i+1,
                                  operation=error.operation, native_error=error.native_error)), flush=True)
            raise SystemExit(1) from None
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
        del guest
        if result.get('host_close_failed') or not (
            result['authenticated'] and result['retired'] and not result['error']
            and (not result['worker_created'] or result['worker_exited']) and distinct == pattern
        ):
            failure = result['usb_failure'] or {}
            if (observe_failed_out and result['error'] == ('out', 'Timeout', ERROR_SEM_TIMEOUT)
                    and failure.get('operation') == 'bulk write'):
                try:
                    observe(backend, port, session_address, after_out_timeout=True)
                except (TransportError, ValueError) as exc:
                    print(json.dumps({'event': 'post_close_after_out_timeout',
                                      'error_type': type(exc).__name__}), flush=True)
            raise SystemExit(1)
        if not observe(backend, port, session_address):
            raise SystemExit(2)


def main():
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument('--resume-aoa', action='store_true')
    cli.add_argument('--return29', action='store_true')
    cli.add_argument('--observe-failed-out', action='store_true',
                     help='Observe USB enumeration after closing a session with bulk OUT error 121')
    args = cli.parse_args()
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
    run_cycles(backend, files, resume=args.resume_aoa, observe_failed_out=args.observe_failed_out)


if __name__ == '__main__':
    main()
