"""Short, read-only check of AA, the phone media state and PC signal. No recording."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
import time

from oasis62_audio import _phone_audio
from oasis75_route import evidence, levels

ROOT = Path(__file__).resolve().parents[2] / 'Workspace' / 'astra90'


def active(data):
    """Reject a stale session even between two five-second counter reports."""
    # Only the independently checked PC52 rear build prints a layout
    # receipt before the seed. It has no receiver or phone at that point.
    if b'rear94 ' in data:
        receipt = re.match(rb'rear94 115646 ((?:0|[1-9][0-9]{0,4})\.[0-9]{1,3})\r?\n'
                           rb'(?=seed ready bt-status 342565 0\r?\n)', data)
        if not receipt or data.count(b'rear94 ') != 1 or not float(receipt[1]) > 0:
            raise ValueError('unexpected rear layout')
        data = data[receipt.end():]
    # The receiver can open before the CE overlay finishes loading.
    header = re.match(rb'(?:A2DP91 (?:open|closed|released)\r?\n)*seed ready bt-(?:pcm|fast|ready|uyvy|rows|guide|status) \d+ 0\r?\n', data)
    if not header or data.count(b'seed ready ') != 1:
        raise ValueError('BT desktop required')
    standby = any(key in header.group() for key in (b'seed ready bt-ready ', b'seed ready bt-uyvy ', b'seed ready bt-rows ', b'seed ready bt-guide ', b'seed ready bt-status '))
    fast = standby or b'seed ready bt-fast ' in header.group()
    claimed = not standby
    parked = terminal = False
    codec = None
    opened = external = playing_surface = False
    auth = frame = boundary = 0
    current_auth = current_frame = False
    sample = pictures = None
    for line in data.splitlines(keepends=True):
        if not line.endswith(b'\n'):
            break
        fields = line.split()
        if not fields:
            continue
        if fields == [b'phone92', b'parked']:
            if not claimed or not terminal or b'seed ready bt-status ' not in header.group():
                raise ValueError('invalid phone release')
            claimed = terminal = False
            parked = True
            current_auth = current_frame = external = playing_surface = False
            sample = codec = pictures = None
            boundary += 1
            continue
        if fields == [b'phone92', b'claimed']:
            if claimed:
                raise ValueError('unexpected desktop handover')
            claimed = True
            parked = terminal = False
        if parked and fields[:2] in ([b'AA90',b'attach'],[b'AA90',b'tls'],[b'AA90',b'resume']):
            raise ValueError('AA while parked')
        if not claimed and ((not parked and fields[0] == b'A2DP91') or fields[:2] in
                            ([b'AA90', b'auth'], [b'AA90', b'frame'], [b'AA90', b'external'])):
            raise ValueError('no authorized desktop handover')
        if fields[0] == b'A2DP91':
            opened = fields[1:] == [b'open']
            if not opened:
                sample = None
                boundary += 1
        elif fields[0] == b'AA90' and len(fields) > 1:
            key = fields[1]
            if key in (b'cleanup',b'release',b'version-failed'):
                terminal = True
            elif key in (b'attach',b'tls',b'request',b'auth',b'frame',b'resume',b'yield',b'retire'):
                terminal = False
            if key.startswith((b'end-',b'guide-')) or key in (
                       b'cleanup',b'release',b'goodbye',b'receive',b'attach',b'incomplete',b'usb',
                       b'rejected',b'output',b'read',b'version-failed'):
                external = playing_surface = False
                current_auth = current_frame = False
                sample = None
                boundary += 1
            if key == b'external':
                external = True
            if key == b'auth':
                auth += 1
                current_auth = external
                current_frame = playing_surface = False
                sample = None
            if key == b'frame':
                frame += 1
                current_frame = playing_surface = current_auth
            if key == b'yield':
                boundary += 1
                playing_surface = False
                sample = None
            if key == b'resume' and current_frame:
                playing_surface = True
        elif line.startswith((b'user power off',b'startup failure')):
            raise ValueError('closed')
        elif fields[0] == b'video92' and fast:
            _, stamp, opens, closes, decoded, rejected, decode_ms, service_ms = fields
            codec = stamp, int(opens)-int(closes), int(decoded), int(rejected)
        elif fields[0] == b'pictures91':
            _, stamp, count, closed = fields
            pictures = stamp, int(count), int(closed)
        elif fields[0] == b'live90' and len(fields)==19 and playing_surface and external and opened:
            if (not auth or not frame or auth != int(fields[11]) or frame != int(fields[12])
                    or not pictures or fields[1] != pictures[0] or pictures[1] < 1):
                raise ValueError('no matching presentation')
            if fast and (not codec or codec[0] != fields[1] or codec[1] != 1 or codec[2] < 1 or codec[3]):
                raise ValueError('no active PC video proof')
            sample = dict(boundary=boundary, t=float(fields[1]), touch=int(fields[3]), lcd=int(fields[5]),
                          auth=auth, released=int(fields[13]), pictures=pictures[1], closed=pictures[2])
            if fast:
                sample['pc_video'] = codec[2]
    if not (opened and external and playing_surface and sample):
        raise ValueError('no active BT session')
    return sample


def snapshot(path):
    if (path.parent != ROOT or not re.fullmatch(r'live[0-9]+\.out',path.name) or path.resolve()!=path
            or not 0 <= time.time()-path.stat().st_mtime <= 12 or path.stat().st_size > 2**21):
        raise ValueError('live counter log required')
    return active(path.read_bytes())


def monitor(name, seconds):
    if not __debug__ or not 5 <= seconds <= 240:
        raise ValueError('duration')
    path = ROOT/name
    first = snapshot(path)
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation
    pid = psutil.win_service_get('Audiosrv').pid()
    if not pid:
        raise ValueError('no Windows audio service')
    with _phone_audio('accessory') as read, ThreadPoolExecutor(1) as pool:
        start = time.monotonic()
        last = first
        while time.monotonic()-start < seconds:
            meters = [s._ctl.QueryInterface(IAudioMeterInformation) for s in AudioUtilities.GetAllSessions()
                      if s.ProcessId == pid]
            job = pool.submit(read)
            peaks = []
            for _ in range(12):
                peaks.append(max((m.GetPeakValue() for m in meters),default=0))
                time.sleep(.085)
            row = dict(streams=len(meters), **levels(peaks), **job.result())
            now = snapshot(path)
            if (any(now[k] != first[k] for k in ('auth','released','closed','boundary'))
                    or any(now[k] < last[k] for k in ('t','lcd','pictures','touch'))):
                raise ValueError('changed session')
            last = now
            print(json.dumps(dict(wall=round(time.time(),3), elapsed=round(time.monotonic()-start,3),
                                  e=evidence(row), **now, **row)), flush=True)


if __name__ == '__main__':
    try:
        monitor(sys.argv[1],int(sys.argv[2]))
    except Exception:
        raise SystemExit('Stopped. Check AA projection, BT receiver, live counters and port 5056.') from None
