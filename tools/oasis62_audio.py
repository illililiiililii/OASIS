"""Read-only local route snapshot. Never log adb, phone names, tracks or user data."""
import argparse
from contextlib import contextmanager
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import socket
import subprocess
import time

KIT = Path(__file__).resolve().parents[2]/'Workspace/work/renew-26-rear-nav-check/android-usb-tools'
PINS = {
    'adb.exe':'bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee',
    'AdbWinApi.dll':'ed20abfb8b423029a2278d3947c1a1235774afd1b0e0e08405591e6f1d237a49',
    'AdbWinUsbApi.dll':'ac658211ac7991ce581f4f2efff86358abdca8eb1bc0f38d7686cbf4215f7c1f',
}
PORT=5056
ROUTES=('speaker','earpiece','usb','a2dp','remote_submix','wired','ble','sco','bus','hdmi')


def summarize(audio):
    """Parse only current blocks, never the historical focus/player event logs."""
    block = None
    known = set()
    counts = Counter()
    route = None
    for row in audio.splitlines():
        line = row.strip().lower()
        if line.startswith('audio focus stack entries'):
            block = 'focus'
            known.add(block)
        elif line == 'players:':
            block = 'players'
            known.add(block)
        elif line == '- stream_music:':
            block = 'stream'
        elif line.startswith('- stream_'):
            block = None
        elif block == 'focus' and re.match(r'^(?:multifocusstack\b|size\b|device\b|-{3,}$)', line):
            # Samsung nests current source rows under unindented per-device headings.
            # Stop on any other top-level heading, including the historical log.
            continue
        elif row and not row[0].isspace():
            block = None
        elif block == 'stream' and line.startswith('devices:'):
            route = [k for k in ROUTES if re.search(r'(?<![a-z])'+k+r'(?![a-z])',line)]
            block = None
        elif block == 'players' and 'piid:' in line and 'state:started' in line:
            counts['started'] += 1
            if 'usage=usage_media ' in line+' ':
                counts['media'] += 1
            elif 'usage=usage_assistance_navigation_guidance' in line:
                counts['guidance'] += 1
        elif block == 'focus' and line.startswith('source:') and ' -- loss: none' in line:
            counts['active_focus'] += 1
            if 'usage=usage_media ' in line+' ':
                counts['media_focus'] += 1
    return dict(music_route=route,
                players={k:counts[k] for k in ('started','media','guidance')} if 'players' in known else None,
                focus={k:counts[k] for k in ('active_focus','media_focus')} if 'focus' in known else None)


def snapshot(path):
    """Latest CE counts and event time at a live sampling boundary."""
    sample = None
    auth = False
    if path.name != 'events.jsonl' or time.time()-path.stat().st_mtime > 30:
        raise ValueError
    with path.open('rb') as stream:
        while line := stream.readline(65537):
            if len(line)>65536:
                raise ValueError
            if not line.endswith(b'\n'):
                break
            row = json.loads(line)
            event = row['event']
            if event in ('end','detach'):
                raise ValueError
            if event=='authenticated':
                auth = True
            if not auth:
                continue
            t = row['t']
            if type(t) not in (float,int) or not 0 <= t <= 86400:
                raise ValueError
            if event=='progress58':
                a = [row['wire'][1], *row['media'][:7]]
                if len(a)!=8 or not all(type(k)==int and 0<=k<2**32 for k in a):
                    raise ValueError
                sample = dict(zip(('wire4','video','video_ack','aac','music_ack','wave','guide','overload'),a))
                sample['progress_s'] = t
            if sample:
                sample['event_s'] = t
    if not sample:
        raise ValueError
    return sample


def invoke(cmd):
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=9, check=True, stdin=subprocess.DEVNULL)
    return result.stdout.decode('utf-8','replace').strip()


@contextmanager
def _phone_audio(expected):
    mode = invoke(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','RemoteSigned',
                   '-File',str(Path(__file__).with_name('return_oasis56_phone.ps1'))])
    if mode!=expected:
        raise ValueError
    for name, digest in PINS.items():
        if sha256((KIT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',PORT))
    base = [str(KIT/'adb.exe'),'-P',str(PORT)]
    shell = [*base,'-d','shell']
    invoke([*base,'start-server'])
    try:
        time.sleep(2)
        if invoke([*shell,'getprop','ro.product.manufacturer'])!='samsung':
            raise ValueError
        def sample():
            start=time.monotonic()
            route=summarize(invoke([*shell,'dumpsys','audio']))
            if not any(route.values()):
                raise ValueError
            return dict(android=route,duration_ms=round((time.monotonic()-start)*1000))
        yield sample
    finally:
        invoke([*base,'kill-server'])


def before_projection():
    """Normal USB mode only. Read Android counters, never start playback."""
    return _phone_audio('normal')


@contextmanager
def connected(path):
    snapshot(path)
    with _phone_audio('accessory') as read:
        def sample():
            before=snapshot(path)
            result=read()
            after=snapshot(path)
            if after['event_s'] < before['event_s']:
                raise ValueError
            return dict(before=before, **result, after=after)
        yield sample


def collect(path):
    with connected(path) as sample:
        return sample()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trial',required=True,type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(collect(args.trial)))
    except Exception:
        raise SystemExit('No route snapshot. Check live authenticated guest, Samsung AOA, kit and free port 5056.') from None
