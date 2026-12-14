"""Match .061 UART power transition landmarks without publishing full log contents."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

KEY = b'ImmediateMsgProc devID (0xe0) FCode 0x14, lpData[0] 0xa5,'
POINTS = (b"Cant' send msg to Voice", b"Cant' send msg to Bluetooth",
          b'HandleRPwr_On --- setting AV', b'[E0 02 1B 03')


def inspect(path):
    data = path.read_bytes()
    lines = data.decode('latin1').splitlines()
    keys = [i for i,line in enumerate(lines) if KEY.decode() in line]
    result = []
    for i in keys:
        stop = min(i+60, len(lines))
        result.append([i+1] + [next((j+1 for j in range(i, stop) if term.decode() in lines[j]), None)
                               for term in POINTS])
    return dict(sha256=sha256(data).hexdigest(), lines=len(lines), matches=result,
                tdmb_off=sum('SetVideoAuthority:: [ TDMB_OFF ]' in line for line in lines),
                rear=sum('LibVideo] ShowRearView ==> (1)' in line for line in lines),
                notify=sum('SetNotifyDMBState' in line for line in lines))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folders', type=Path, nargs='+')
    for folder in p.parse_args().folders:
        log, = folder.glob('*.serial.log')
        print(json.dumps(inspect(log)))
