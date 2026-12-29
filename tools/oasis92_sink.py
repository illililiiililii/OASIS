"""Scoped recovery of a silent Windows A2DP SNK stream. No pairing or playback."""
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


def recover(lookup, meter_of, sleep=time.sleep):
    """One explicit request. Never toggle a user-muted or replacement session."""
    session = lookup()
    if session is None:
        return 'unmatched'
    instance = session.InstanceIdentifier
    volume = session.SimpleAudioVolume
    if not instance or volume.GetMute() or not volume.GetMasterVolume():
        return 'protected'
    meter = meter_of(session)
    if signal(meter, 40, sleep):
        return 'signal'
    current = lookup()
    if current is None or current.InstanceIdentifier != instance:
        return 'changed'
    if volume.GetMute() or not volume.GetMasterVolume():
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
    current = lookup()
    if current is None or current.InstanceIdentifier != instance:
        return 'changed'
    return 'recovered' if hits >= 2 else 'quiet'


def windows(name):
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation

    service = psutil.win_service_get('Audiosrv').pid()
    endpoint = AudioUtilities.GetSpeakers()

    def lookup():
        device = AudioUtilities.GetSpeakers()
        if (device.id != endpoint.id or device.EndpointVolume.GetMute()
                or not device.EndpointVolume.GetMasterVolumeLevelScalar()
                or psutil.win_service_get('Audiosrv').pid() != service):
            return None
        return select(AudioUtilities.GetAllSessions(), service, name)

    return recover(lookup, lambda s: s._ctl.QueryInterface(IAudioMeterInformation))


if __name__ == '__main__':
    try:
        if sys.argv[1:] != ['--matched-sink'] or sys.stdin.isatty():
            raise ValueError('private input required')
        raw = sys.stdin.buffer.read(1025)
        if not 0 < len(raw) <= 1024:
            raise ValueError('missing sink')
        print(windows(raw.decode('utf-8')))
    except RestoreError:
        print('restore-error')
    except Exception:
        print('unavailable')
        raise SystemExit(1)
