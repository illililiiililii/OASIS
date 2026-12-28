"""Replay only completed writes through manager rename; no real medium or update source."""
from collections import deque
from contextlib import ExitStack
from hashlib import sha256
import json
import os
import sys
from check86_outage import (Desktop, fm_powerup, ROM, PINS, v, SimpleQueue, Event)
from check89_manager import (lab, OUT, MANAGER, BACKUP, factory89, ROOT, entry,
                             records, read_sectors, mount)
from gates46_resume import stock, read_files


CUT='dba70d9b2577f5b1c86e09d2c60e9daabde57191bcbed3ea77f6d48bd0701d9f'


def source(stack,stop):
    if stop not in (13,14):raise ValueError('unreviewed prefix')
    p=OUT/'factory89-manager.json'
    assert p.resolve()==p and lab.file_hash(p)==CUT
    ref=json.loads(p.read_bytes())
    assert ref['from_cmd']==13 and ref['rows'][0]['phase']=='deleted'
    js,_=factory89('install-applied')
    t=js[-1][0].parent/'oem.mmc'
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
    stack.enter_context(lab.read_share(t))
    assert t.resolve()==t and lab.file_hash(t)==ref['trace'] and js[-1][1]==ref['journal']
    image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                stack.enter_context(lab.STOCK.open('rb')))
    parts,data=read_sectors(image,js[:-1])
    start,last=parts[0]['lba']
    expected=stock()
    expected['/install.a']=sha256(b'\1').digest()
    with mount(image,parts,data,0) as fs:
        assert read_files(fs)==expected
        original=entry(fs,MANAGER)
    with t.open('rb') as stream:
        for n,lba,raw in records(stream):
            assert start<=lba<=lba+len(raw)//512-1<=last
            for i in range(0,len(raw),512):
                data[lba+i//512]=raw[i:i+512]
            if n==stop:break
    assert n==stop and lba==start+ROOT+2
    expected[BACKUP]=expected.pop(MANAGER)
    if stop==14:
        assert ref['rows'][1]['phase']=='empty'
        expected[MANAGER]=sha256(b'').digest()
    with mount(image,parts,data,0) as fs:
        assert read_files(fs)==expected
        before,chain,_=entry(fs,BACKUP)
        assert original[:2]==(before,chain) and before==ref['old']
        marker=entry(fs,'/install.a')[1]
        assert len(chain)==967 and len(marker)==1
    first=lab.DISK_START_LBA
    image.seek(0)
    card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(data)
    card.read_requests=deque(maxlen=65536)
    def sectors(numbers):
        return {start+ROOT+c-2 for c in numbers}
    return (image,parts),card,{'header':sectors(chain[:1]),'backup':sectors(chain),'marker':sectors(marker),
                 'manager_dir':sectors([4]),'root_dir':sectors([2])},(start,last)


def evidence(card,tracking,diska):
    assert 0<len(card.read_requests)<card.read_requests.maxlen
    hits=set()
    for a,count in card.read_requests:
        hits.update(range(a,a+count))
    return dict(requests=len(card.read_requests),unique=len(hits),
                reads={k:len(hits&s) for k,s in tracking.items()},
                changes={k:len(card.overlay.keys()&s) for k,s in tracking.items()},
                diska=sum(diska[0]<=s<=diska[1] for s in card.overlay))


def after_boot(image,parts,card):
    data=card.initial_sectors|card.overlay
    with mount(image,parts,data,0) as fs:
        actual=read_files(fs)
    other=stock()
    old=other.pop(MANAGER)
    def state(k):
        if k not in actual:return 'absent'
        value=actual.pop(k)
        return 'stock' if value==old else 'empty' if value==sha256(b'').digest() else 'different'
    result=dict(manager=state(MANAGER),backup=state(BACKUP),
                marker=actual.pop('/install.a',None)==sha256(b'\1').digest())
    result['other_stock']=actual==other
    return result


def main(tag,cut='13'):
    import re
    cut=int(cut)
    if (not __debug__ or not tag.isascii() or not tag.isalnum() or not tag.startswith('cut89rename')
        or lab.disk_usage(lab.WORK).free<10<<30):raise ValueError('private CE boot only')
    assert all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=lab.WORK/'astra62'/tag
    assert out==out.resolve()
    out.mkdir()
    with ExitStack() as stack:
        snapshot,card,tracking,diska=source(stack,cut)
        print('cold after',cut,'with .up and marker, no USB',flush=True)
        g=Desktop(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        try:
            stop=g.run_window(1100)['stop']
            u=bytes(g.uart.output).lower()
            trace=[m.group().decode('ascii') for m in re.finditer(
                rb'install\.a|ucomh_new\.(?:up|exe)|rename (?:ok|fail)|fault:\s*(?:0x)?[a-f0-9]+|usb mode|install\.exe',u)]
            result=dict(cut=CUT,cmd=cut,trace=trace,after=after_boot(*snapshot,card),
                        stop=stop,ticks=g.clock_ticks(),steps=g.step,
                        consent=bool(g.consent),navigation_ready=g.navigation_ready,
                        virtual_writes=len(card.overlay),usb=False,physical=False,
                        media=evidence(card,tracking,diska),
                        events={s.decode():u.count(s) for s in
                                (b'complete register process -- path_av',b'path_navi',
                                 b'app_agree_navi2cubis',b'onhardkey',b'can create explorer',
                                 b'ucomh_new.up',b'ucomh_new.exe',b'install.a',b'install.exe',
                                 b'fault:',b'systemshutdown')},
                        screens={s:sha256((out/(s+'.png')).read_bytes()).hexdigest() for s in
                                 ('before-position','before-menu','after-menu') if (out/(s+'.png')).exists()})
            print(json.dumps(result),flush=True)
            passed=stop=='guest_stopped' and g.step==3 and not g.index and not g.viewing
            with (out/('measure.json' if passed else 'failure.json')).open('x') as stream:
                json.dump(result,stream,indent=2)
            if not passed:raise RuntimeError('boot stopped before normal operation')
        finally:
            g.stock_renderer.close()


if __name__=='__main__':main(*sys.argv[1:])
