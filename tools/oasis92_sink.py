"""Scoped recovery of a silent Windows A2DP SNK stream. No pairing or playback."""
from functools import lru_cache
import sys
import time

FLOOR = 10 ** (-90 / 20)


def select(sessions, service, name):
    # The owner already checked USB, classic pairing and WinRT sink identity.
    # Display names alone do not establish identity. Require the sole active
    # Audiosrv A2DP stream on the default output and an exact device suffix.
    if not name or not service or any(ord(ch) < 32 for ch in name):
        return None
    active = [s for s in sessions if s.ProcessId == service and s.State == 1
              and s.DisplayName.endswith(' A2DP SNK)')]
    if len(active) != 1 or not active[0].DisplayName.endswith('(' + name + ' A2DP SNK)'):
        return None
    return active[0]


def signal(meter, count, sleep=time.sleep):
    hits = 0
    for _ in range(count):
        value = meter.GetPeakValue()
        if not 0 <= value <= 1:
            raise ValueError('invalid meter')
        hits += value > FLOOR
        sleep(.05)
    return hits


class RestoreError(Exception):
    pass


def recover(lookup, meter_of, sleep=time.sleep, *, allow=None):
    """One bounded request. Never toggle a user-muted or replacement session."""
    session = lookup()
    if session is None:
        return 'unmatched'
    instance = session.InstanceIdentifier
    volume = session.SimpleAudioVolume
    if not instance:
        return 'unmatched'
    if volume.GetMute() or not 0 < volume.GetMasterVolume() <= 1:
        return 'protected'
    def finish(status):
        current = lookup()
        if current is None or current.InstanceIdentifier != instance:
            return 'changed'
        if volume.GetMute() or not 0 < volume.GetMasterVolume() <= 1:
            return 'protected'
        return status

    meter = meter_of(session)
    if signal(meter, 40, sleep):
        return finish('signal')
    if allow is not None and not allow():
        return 'cancelled'
    current = lookup()
    if current is None or current.InstanceIdentifier != instance:
        return 'changed'
    last = meter.GetPeakValue()
    if not 0 <= last <= 1:
        raise ValueError('invalid final meter')
    if last > FLOOR:
        return finish('signal')
    if volume.GetMute() or not 0 < volume.GetMasterVolume() <= 1:
        return 'protected'
    # Keep this exact COM reference. Re-enumerating after a disconnect
    # could accidentally unmute a different session.
    try:
        volume.SetMute(1, None)
        sleep(.25)
    finally:
        # A stop/exception between the two operations must still restore
        # the original state. Never look up a new instance to do so.
        for _ in range(4):
            try:
                volume.SetMute(0, None)
                if not volume.GetMute():
                    break
            except Exception:
                pass
            sleep(.05)
        else:
            raise RestoreError
    hits = signal(meter, 50, sleep)
    return finish('recovered' if hits >= 2 else 'quiet')


@lru_cache(maxsize=1)
def _free_task_memory():
    import ctypes as c
    free=c.WinDLL('ole32').CoTaskMemFree
    free.argtypes=(c.c_void_p,)
    free.restype=None
    return free


def _owned_string(get):
    """Use the raw comtypes out parameter before conversion loses its address."""
    import ctypes as c
    release=_free_task_memory()
    value=c.c_wchar_p()
    try:
        status=get(c.byref(value))
        if status!=0:
            raise OSError('audio string query failed')
        return value.value
    finally:
        release(value)  # CoTaskMemFree(NULL) is permitted.


def endpoint_id(handle):
    return _owned_string(handle._IMMDevice__com_GetId)


@lru_cache(maxsize=1)
def _session_type():
    from pycaw.utils import AudioSession

    class OutputSession(AudioSession):
        @property
        def InstanceIdentifier(self):
            return _owned_string(self._ctl._IAudioSessionControl2__com_GetSessionInstanceIdentifier)

        @property
        def DisplayName(self):
            return _owned_string(self._ctl._IAudioSessionControl__com_GetDisplayName)

    return OutputSession


def default_output():
    """Resolve the current render endpoint without enumerating its property store."""
    from pycaw.utils import AudioUtilities,AudioDevice,EDataFlow,ERole
    handle=AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(
        EDataFlow.eRender.value,ERole.eMultimedia.value)
    key,state=endpoint_id(handle),handle.GetState()
    if not key or state!=1:  # DEVICE_STATE_ACTIVE
        raise ValueError('no active render endpoint')
    return AudioDevice(key,state,{},handle)


def output_sessions(device,*owners):
    """Only inspect sessions on this exact endpoint. No cached session list."""
    from pycaw.utils import IAudioSessionControl2
    OutputSession=_session_type()
    items=device.AudioSessionManager.GetSessionEnumerator()
    found=[]
    for i in range(items.GetCount()):
        ctl=items.GetSession(i).QueryInterface(IAudioSessionControl2)
        if ctl.GetProcessId() in owners:
            found.append(OutputSession(ctl))
    return found


def matched_output(key,service,name,service_pid):
    device=default_output()
    def unchanged(d):
        return (d.id==key and not d.EndpointVolume.GetMute()
                and 0<d.EndpointVolume.GetMasterVolumeLevelScalar()<=1
                and service and service_pid()==service)
    if not unchanged(device):
        return None
    result=select(output_sessions(device,service),service,name)
    # A device switch during enumeration is a cancellation, even if the
    # old device still returns a live session with the same friendly name.
    return result if result is not None and unchanged(default_output()) else None


def windows(name, *, automatic=False):
    import psutil
    from pycaw.api.endpointvolume import IAudioMeterInformation

    def service_pid():
        return psutil.win_service_get('Audiosrv').pid()
    service=service_pid()
    key=default_output().id

    def lookup():
        return matched_output(key,service,name,service_pid)

    meter = None

    def acquire(session):
        nonlocal meter
        meter = session._ctl.QueryInterface(IAudioMeterInformation)
        return meter

    return recover(lookup, acquire, allow=(lambda: stream_still_active(meter)) if automatic else None)


def await_permission(meter, ready):
    """Keep sampling on the COM owner thread until the receiver answers."""
    silent = True
    while not ready(.05):
        value = meter.GetPeakValue()
        if not 0 <= value <= 1:
            raise ValueError('invalid meter')
        if value > FLOOR:
            silent = False
    return silent


def stream_still_active(meter):
    """Only the pipe read runs off-thread. EOF and malformed replies deny."""
    from threading import Event, Thread
    ready = Event()
    granted = False

    def read():
        nonlocal granted
        try:
            granted = sys.stdin.buffer.readline(8) in (b'P\n', b'P\r\n')
        finally:
            ready.set()

    print('check', flush=True)
    worker = Thread(target=read)
    worker.start()
    try:
        silent = await_permission(meter, ready.wait)
    finally:
        worker.join()
    return silent and granted


if __name__ == '__main__':
    try:
        if sys.argv[1:] not in (['--matched-sink'], ['--active-stream']) or sys.stdin.isatty():
            raise ValueError('private input required')
        automatic = sys.argv[1] == '--active-stream'
        raw = (sys.stdin.buffer.readline(1025).rstrip(b'\r\n') if automatic
               else sys.stdin.buffer.read(1025))
        if not 0 < len(raw) <= 1024:
            raise ValueError('missing sink')
        print(windows(raw.decode('utf-8'), automatic=automatic))
    except RestoreError:
        print('restore-error')
    except Exception:
        print('unavailable')
        raise SystemExit(1)
