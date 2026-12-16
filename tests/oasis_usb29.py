"""Compare virtual USB full readback and random access with no guest or device."""
from contextlib import ExitStack
from hashlib import sha256
import json
import psutil
import random
from time import perf_counter, process_time
from av11_bind import bind
from oasis26_oem import BUILD, WORK
from gd13my_usb_32k import staged_usb_32k

BUNDLE=WORK/'oasis29/explorer-2'
PIN='464f8dd7b1e19c9a50db98142b66486dd1efe4b91162153740bffbb5ac088a46'


def trial():
    p=psutil.Process()
    carrier=BUILD/'oem-full-execution/stock-usb.img'
    with bind(BUNDLE,PIN) as check, carrier.open('rb') as f, ExitStack() as stack:
        initial=p.memory_info().rss
        t=perf_counter()
        c=process_time()
        media,report=staged_usb_32k(f,BUNDLE,stack)
        wall=perf_counter()-t
        cpu=process_time()-c
        rss=p.memory_info().rss
        rng=random.Random(29)
        h=sha256()
        t=perf_counter()
        for origin,data in media.extents:
            for i in (0,1,32767,len(data)-1,4194303,4194304):
                media.seek(origin+i)
                h.update(media.read(1024))
        for i in range(2048):
            media.seek(512*rng.randrange(media.size//512))
            h.update(media.read(512))
        random_time=perf_counter()-t
        check()
        report.update(initial=initial,after=rss,peak=p.memory_info().peak_wset,
                      seconds=wall,cpu=cpu,random_seconds=random_time,probes=h.hexdigest())
        return report


if __name__=='__main__':
    print(json.dumps(trial()))
