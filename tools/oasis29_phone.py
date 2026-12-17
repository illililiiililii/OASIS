"""OASIS isolated owner cycling. No physical camera, display, mic or USB reset."""
import json
import os
from hashlib import sha256
from pathlib import Path
import re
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


class ReconnectTrial(Device):
    """Collect only shutdown records from the emulated CE diagnostics file."""

    grace = True
    log_handle = 0x9002
    log_limit = 128 * 1024
    shutdown_record = re.compile(rb'\d+ (local_goodbye|local_retired|projection_exit) \d+ \d+')

    def __init__(self, files, elapsed):
        super().__init__(files, 3)
        self.elapsed = elapsed
        self.field_size = 0
        self.shutdown = []
        self.first_out = None

    def GetFileAttributesW(self, path, *args):
        if self.text(path) == r'\DiskA3\i30-aa-diagnostics.opt':
            return 0x80
        return super().GetFileAttributesW(path, *args)

    def CreateFileW(self, path, *args):
        if self.text(path) == r'\DiskA3\i30-aa-diagnostics.log':
            return self.log_handle
        return super().CreateFileW(path, *args)

    def SetFilePointer(self, handle, *_):
        assert handle == self.log_handle
        return self.field_size

    def WriteFile(self, handle, data, size, written, *_):
        assert handle == self.log_handle and size <= self.log_limit - self.field_size
        for line in bytes(self.cpu.mem_read(data, size)).splitlines():
            if self.shutdown_record.fullmatch(line):
                tick, name, a, b = line.decode('ascii').split()
                self.shutdown.append({'event': name, 'guest_ms': int(tick), 'a': int(a), 'b': int(b),
                                      'elapsed_ms': self.elapsed()})
        self.field_size += size
        self.put(written, size)
        return 1

    def GetIdleTime(self, *_):
        return 0xffffffff

    def GlobalMemoryStatus(self, *_):
        return 0

    def CloseHandle(self, handle, *args):
        if handle == self.log_handle:
            return 1
        return super().CloseHandle(handle, *args)

    def bulk(self, pipe, callback, context, flags, size, data, physical):
        first = pipe == 1 and not flags & 128 and self.first_out is None
        if first:
            self.first_out = {'started_ms': self.elapsed(), 'requested': size}
        result = super().bulk(pipe, callback, context, flags, size, data, physical)
        if first:
            self.first_out.update(ended_ms=self.elapsed(), succeeded=bool(result), error=self.last_failure)
        return result


def port_state(backend, port, session_address):
    rows = [d for d in backend.devices() if d.port == port]
    if len(rows) > 1 or any(d.mass_storage for d in rows):
        raise ValueError('ambiguous or storage port')
    if not rows:
        return 'absent', 'unavailable'
    d = rows[0]
    mode = {p.Samsung: 'normal', p.Accessory: 'aoa'}.get((d.vendor, d.product))
    if mode is None:
        raise ValueError('unexpected device on observed port')
    address = 'unavailable'
    if mode == 'aoa' and session_address is not None and d.address is not None:
        address = 'same' if d.address == session_address else 'different'
    return mode, address


def verified_close(result, markers):
    shutdown = [(r['event'], r['a'], r['b']) for r in markers]
    return bool(
        result['authenticated'] and result['retired'] and not result['error']
        and (result.get('host_close') or {}).get('winusb_free') is True
        and (result.get('host_close') or {}).get('file_close') is True
        and (shutdown == [('local_goodbye', 1, 0), ('local_retired', 1, 0), ('projection_exit', 12, 1)]
             or shutdown == [('local_goodbye', 1, 0), ('local_retired', 1, 0), ('projection_exit', 2, 1)])
    )


def run_reconnect_pair(backend, files):
    """Run one clean session and one reconnect, with no mode reset or replay."""
    from gc import collect

    port = '1-1'
    start = monotonic()

    def elapsed():
        return round((monotonic() - start) * 1000, 3)

    def emit(event, **fields):
        print(json.dumps({'event': event, 'elapsed_ms': elapsed(), **fields}), flush=True)

    mode, _ = port_state(backend, port, None)
    emit('same_cable_start', mode=mode)
    if mode != 'normal':
        return 4
    for session in (1, 2):
        guest = ReconnectTrial(files, elapsed)
        try:
            link = p.acquire(backend, port, mode == 'normal')
        except TransportError as error:
            emit('same_cable_acquire_failed', session=session, operation=error.operation,
                 native_error=error.native_error)
            return 1
        address = link.device.address
        emit('same_cable_interface_open', session=session, transport=link.transport,
             interface=link.interface_number, input_pipe=link.input_endpoint, output_pipe=link.output_endpoint)
        try:
            result = trial_and_close(guest, link)
        except Exception as error:
            emit('same_cable_trial_failed', session=session, error_type=type(error).__name__,
                 shutdown=guest.shutdown, first_out=guest.first_out,
                 host_close=getattr(link.device, 'close_status', None))
            return 1
        complete = verified_close(result, guest.shutdown)
        emit('same_cable_trial', session=session, shutdown=guest.shutdown, first_out=guest.first_out,
             verified_close=complete, **result)
        del guest
        collect()
        if not complete:
            return 1
        if session == 1:
            previous = None
            for _ in range(21):
                current = port_state(backend, port, address)
                if current != previous:
                    emit('same_cable_usb_mode', mode=current[0], aoa_address=current[1])
                    previous = current
                sleep(.15)
            mode = previous[0]
            if mode == 'absent':
                return 2
    return 0


def observe(backend, port, session_address, *, after_out_timeout=False):
    start = monotonic()
    transitions = []
    address_transitions = []
    mode = 'absent'
    while monotonic() - start < 45:
        mode, address_state = port_state(backend, port, session_address)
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
    cli.add_argument('--same-cable-pair', action='store_true',
                     help='Record one normal session and one reconnect without an external USB reset')
    args = cli.parse_args()
    if args.same_cable_pair and (args.resume_aoa or args.observe_failed_out):
        cli.error('--same-cable-pair uses its own normal-start and observation rules')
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
    if args.same_cable_pair:
        raise SystemExit(run_reconnect_pair(backend, files))
    run_cycles(backend, files, resume=args.resume_aoa, observe_failed_out=args.observe_failed_out)


if __name__ == '__main__':
    main()
