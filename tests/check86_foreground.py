"""Demonstrate the camera label blind area using the existing local .061 fixture."""
import json
from pathlib import Path
from PIL import Image
from av9_lcd import camera_number
from check85_composite import stock85, RGB565, countdown_luma, LcdDisplay, array, sha256
from oasis75_camera import STOCK_PRIMARY, STOCK_KEY_PIXELS, acquisition
from oasis79_order import read


def demo():
    source=stock85()
    pixels=array('H',source)
    if sha256(source).hexdigest()!=STOCK_PRIMARY or pixels.count(0xf818)!=STOCK_KEY_PIXELS:
        raise ValueError('fixture changed')
    simulated=bytearray(b'\x80\0'*(720*576))
    simulated[1::2]=countdown_luma(3,720,576)
    video=LcdDisplay().convert_uyvy(simulated[:685400],700,476,1440,(800,480))
    rgb=b''.join(video[3*j:3*j+3] if x==0xf818 else RGB565[x] for j,x in enumerate(pixels))
    result=[]
    for rows in (0,279,379,394,400,430,479,480):
        partial=rgb[:2400*rows]+bytes(2400*(480-rows))
        image=Image.frombytes('RGB',(800,480),partial)
        result.append(dict(rows=rows,number=camera_number(image),
                           keys=pixels[:800*rows].count(0xf818),
                           sha256=sha256(partial).hexdigest()))
    if not all(i['number']==3 for i in result[-4:]):
        raise ValueError('blind area changed')
    return result


def check(folder):
    _,_,frames=read(folder)
    try:
        acquisition([s for s in frames if s.get('seq',0)<=8])
        acquisition(frames)
        return 'pass'
    except ValueError as error:
        return 'FAIL: '+str(error)


if __name__=='__main__':
    import sys
    print(json.dumps(dict(synthetic=demo(),
          archived={Path(p).name:check(Path(p)) for p in sys.argv[1:]}),indent=2))
