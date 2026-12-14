"""Record host-time LCD changes without retaining any phone image or audio."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
from time import monotonic, sleep, time

from PIL import Image
from av9_lcd import camera_number


def single(run, suffix):
    path, = run.glob("gd13my-window-*"+suffix)
    return path


def sample(run, output, seconds):
    lcd = single(run, '.png')
    uart = single(run, '.serial.log')
    if lcd.stem+'.serial.log' != uart.name:
        raise ValueError('UART and LCD names differ')
    last = None
    deadline = monotonic()+seconds
    with output.open('x', encoding='ascii') as out:
        while monotonic()<deadline:
            try:
                blob=lcd.read_bytes()
                h=sha256(blob).hexdigest()
                if h!=last:
                    t=time()
                    im=Image.open(io.BytesIO(blob)).convert('RGB')
                    if im.size!=(800,480):
                        raise ValueError('Unexpected LCD size')
                    record=dict(t=t, uart=uart.stat().st_size, frame=camera_number(im),
                                h=h, black=not im.getbbox())
            except (PermissionError, FileNotFoundError, Image.UnidentifiedImageError):
                sleep(.35)
                continue
            if h!=last:
                print(json.dumps(record),file=out,flush=True)
                last=h
            sleep(.35)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=int,default=350)
    args=p.parse_args()
    sample(args.run,args.output,args.seconds)
