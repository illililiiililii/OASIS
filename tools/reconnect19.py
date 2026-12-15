"""OASIS. Reduce private logs to separate listener and USB event sequences."""
from pathlib import Path
import hashlib
import json
import re
import sys

GUEST = ('TLS ClientHello sent', 'authenticated service discovery completed',
         'FF10: first 800x480', 'FF10: DD accepted I420', 'OASIS16 STOP other',
         'OASIS17 DOWN sent', 'OASIS17 UP sent')
MARKERS = re.compile(r'\b(\d+) (usb_accessory_open|usb_accessory_end|usb_gate_cancelled|local_goodbye|local_retired|projection_exit|usb_auth_end) (\d+) (\d+)\b')
HOST = (('04e8:6860 가상 포트 연결', 'mtp'),
        ('18d1:2d01 가상 포트 연결', 'aoa'),
        ('USB bulk write timed out [native=121]', 'out_timeout_121'),
        ('WinCE Android Auto 버전 요청', 'version_out'),
        ('실폰 Android Auto 버전 응답 수신', 'version_in'),
        ('기기 분리 · USB 재열거', 'detach'))

def reduce_logs(serial, host):
    sessions = []
    for epoch in serial.split('i30 USB attach ready.')[1:]:
        row = dict(events=[], opens_after_confirmed_exit=0)
        confirmed = False
        for line in epoch.splitlines():
            match = MARKERS.search(line)
            if match:
                t, event, a, b = match.groups()
                if confirmed and event == 'usb_accessory_open':
                    row['opens_after_confirmed_exit'] += 1
                row['events'].append([int(t), event, int(a), int(b)])
                if event == 'projection_exit' and (a,b) == ('12','1'):
                    confirmed = True
            for label in GUEST:
                if label in line:
                    row['events'].append(label)
        if not confirmed:
            row['opens_after_confirmed_exit'] = None
        sessions.append(row)
    events = []
    for line in host.splitlines():
        if '버전 요청' in line and '실패' in line and 'native=121' not in line:
            events.append('other_write_error')
            continue
        for label, name in HOST:
            if label in line:
                events.append(name)
                break
    return dict(listeners=sessions, host=events)

if __name__ == '__main__':
    folder = Path(sys.argv[1])
    logs = []
    for suffix in ('serial', 'usb-host'):
        path, = folder.glob('*.'+suffix+'.log')
        logs.append(path.read_bytes())
    result = reduce_logs(*(x.decode('utf-8', errors='replace') for x in logs))
    result['sha256_serial_usb'] = [hashlib.sha256(x).hexdigest() for x in logs]
    print(json.dumps(result, indent=2))
