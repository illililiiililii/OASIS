"""PC only. Reboot a pinned .061 prepared journal with no installer on USB."""
from contextlib import nullcontext,redirect_stdout
import json
import os
import sys
from oasis26_oem import (WORK,STOCK,MEDIA,CLOCK,BUILD,OEM,NAV,hold,bind,file_hash)
from gates43_guest import PIN
from gates44_media import validate
from oasis27_trace import capture
import verify_gd13my_oem_media as bench


def run(mode,name):
    assert mode in ('absent','diagnostic') and name.isalnum()
    out=WORK/'astra45'/name
    out.mkdir()
    seed=WORK/'astra42/cycle-A009/install-prepared/writes.bin'
    journals=[(seed,'49e6a09b077e77774e0bc8e7f0acd427b4fdc4dcbb4b3e1ec4c2a00b848dbea2')]
    bench.ROM_PATH=BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'
    from oasis29_explorer import ROM_SHA256
    assert file_hash(bench.ROM_PATH)==ROM_SHA256
    assert file_hash(CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(CLOCK)
    panel=out/'panel.txt'
    panel.touch()
    cmd=['--media',MEDIA,'--stock-launcher','--calibrate','--micom-stock-dir',OEM/'GD13MY',
         '--volatile-writes','--disk',STOCK,'--frame',out/'oem.png','--update-journal',seed,
         '--boot-clock-mhz',32,'--trace-ucomh','--software-gl-app',NAV,'--assist-navigation',
         '--seconds',160,'--ui-control',panel,'--ram-journal',out/'writes.bin']
    if mode=='absent':
        cmd+=['--without-usb']
        guard=nullcontext()
    else:
        kit=WORK/'astra43/kit43'
        guard=bind(kit,PIN)
        cmd+=['--usb-disk',BUILD/'oem-full-execution/stock-usb.img','--staged-usb',kit,'--staged-usb-32k']
    with hold(STOCK,MEDIA,journals),guard as check,(out/'mmc').open('xb') as stream:
        if check:check()
        capture(stream)
        sys.argv[1:]=list(map(str,cmd))
        with (out/'report.json').open('x') as report,redirect_stdout(report):
            rc=bench.main()
        if check:check()
        assert file_hash(seed)==journals[0][1]
        return rc


if __name__=='__main__':
    if not __debug__:raise ValueError()
    raise SystemExit(run(*sys.argv[1:]))
