"""OASIS guest icon observation. Only emit shape changes, never save pixels."""
from pathlib import Path
from PIL import Image
import time, sys, json, io
path=next(Path(sys.argv[1]).glob('gd13my-window-*.png'))
start=time.perf_counter()
last=None
while time.perf_counter()-start<95:
    try:
        stat=path.stat()
        data=path.read_bytes()
        if len(data)!=stat.st_size or path.stat().st_mtime_ns!=stat.st_mtime_ns:
            time.sleep(.1)
            continue
        with Image.open(io.BytesIO(data)) as im:
            if im.size!=(800,480):break
            img=im.crop((22,418,66,462)).convert('L')
            count=sum(n>150 for n in img.getdata())
            mask=[(i%44,i//44) for i,v in enumerate(img.getdata()) if v>150]
            groups=0
            left=set(mask)
            while left:
                groups+=1
                stack=[left.pop()]
                while stack:
                    x,y=stack.pop()
                    for t in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                        if t in left:
                            left.remove(t);stack.append(t)
            shape=groups if 1<=groups<=10 else -1
            if shape!=last:
                print(json.dumps(dict(t=time.perf_counter(),groups=shape,pixels=count)),flush=True)
                last=shape
    except (OSError,SyntaxError,ValueError): pass
    time.sleep(.35)
