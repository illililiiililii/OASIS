"""Offline ARM+C64x+ test. Switch only at an IDR after a full release.
Host libavcodec is the SW reference. No display, phone or physical devices.
"""
from argparse import ArgumentParser, Namespace
from hashlib import sha256
from types import SimpleNamespace
import json

from oasis_async_replay import run
from oasis_stream_guest import Source, decoder, reference, LcdDisplay, BASE, WORK


def switch(order, length):
    bridge = BASE/'ti-codec-static/rom/dsp_bridge.dll'
    lib = WORK/'astra35/read36f/libc6x.dll'
    for path, digest in (
        (bridge,'4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'),
        (lib,'8ebd51c93f7fb70f794f7d65c1791ba523a9e03b636ac6730a299bbd58de3a5c')):
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('unknown lab artifact')
    source = Source(length*len(order),length)
    codec, display = decoder(), LcdDisplay()
    golden = [reference(codec,display,x)['uyvy'] for x in source.units]
    for index, mode in enumerate(order):
        part = slice(length*index,length*(index+1))
        src = SimpleNamespace(units=source.units[part],keys=source.keys[part],hashes=source.hashes[part])
        if src.keys != [True]+[False]*(length-1):
            raise ValueError('not a single GOP')
        if mode == 'sw':
            codec = decoder()
            output = [reference(codec,display,x)['uyvy'] for x in src.units]
            del codec
            retired = 0
        else:
            report = run(Namespace(bridge=bridge,lib=lib,count=length,gop=length,
                model=True,explore=True,follow=True,low=True,video_guest=True,width=800,height=480,
                pa=0x60100000,ownership=True,dmb=None,neutral_control=False,delay_reads=0,
                licfg_reset=False,sdram_queue=False),source=src)
            retired = report['retired']
            if not report['verified'] or retired != length+1:
                raise ValueError('unreleased DSP session')
            output = [p['packed_sha256'] for p in report['records'][1:]]
        if output != golden[part]:
            raise ValueError(('switch corrupted output',index,mode))
        yield dict(gop=index,decoder=mode,matched=len(output),dsp_returns=retired)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('--order',nargs='+',choices=['sw','dsp'],default=['sw','dsp','sw','dsp','sw'])
    p.add_argument('--length',type=int,default=8)
    args = p.parse_args()
    if not __debug__ or not 2 <= args.length <= 120 or len(args.order)*args.length > 1200:
        p.error('require assertions, 2..120 frames per GOP, at most 1200 total')
    for result in switch(args.order,args.length):
        print(json.dumps(result),flush=True)
