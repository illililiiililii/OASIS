"""Stock .061 reboot from the exact install.a directory deletion, before final FAT cleanup."""
import json
import sys
from contextlib import contextmanager
from unittest.mock import patch

import check87_live as live
from check87_order import window
from check87_cycle import lab,read_sectors,AppPartitionOverlay,mount,read_files,baseline

BACKUP='/application/ucomh_new.up'


def assert_manifest(image,parts,overlay,mode,allow_cleanup=False):
    expected=baseline()['stock_app' if mode=='after' else 'a009_app']
    old=baseline()['a009_app' if mode=='after' else 'stock_app']
    with mount(image,parts,overlay,0) as fs:
        actual=read_files(fs)
    up=actual.pop(BACKUP,None)
    assert actual=={p:bytes.fromhex(d['sha256']) for p,d in expected.items()}
    assert (allow_cleanup and up is None) or up==bytes.fromhex(old['/application/ucomh_new.exe']['sha256'])
    return len(actual),up is not None


def source(stack,mode,*,tag):
    paths=live.chain('after')[:6 if mode=='after' else 3]
    data={}
    result=window(paths,data)
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,paths))
    image=AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                              stack.enter_context(lab.STOCK.open('rb')))
    parts,_=read_sectors(image,paths[:1])
    before=assert_manifest(image,parts,data,mode)
    pref=live.config(image,parts,data)
    assert len(pref)==8118 and live.sha256(pref).hexdigest()==live.PREF
    image.seek(0)
    lo=lab.DISK_START_LBA
    card=live.v.ReadOnlyHsMmc(image,first_lba=lo,writable_lbas=(lo,lo+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(data)
    print('cut',before,'pending writes',result['absent_before_final'],flush=True)
    @contextmanager
    def evaluate():
        yield
        after=assert_manifest(image,parts,card.initial_sectors|card.overlay,mode,True)
        inside=[sum(part['lba'][0]<=sector<=part['lba'][1] for sector in card.overlay) for part in parts]
        assert sum(inside)==len(card.overlay)
        root=live.ROOT/tag
        monitor=(root/'uart.bin').read_bytes()
        doc=dict(mode=mode,pending=result['absent_before_final'],up_before=before[1],up_after=after[1],
                 app_exact_without_up=after[0],install_request=monitor.lower().count(b'install.exe'),
                 settings=live.PREF,media_writes=inside,installed_on_vehicle=False,
                 evidence=lab.file_hash(root/'evidence.json'))
        print('inspection',json.dumps(doc))
        (root/'cut.json').write_text(json.dumps(doc,indent=2))
    stack.enter_context(evaluate())
    return card,image,parts,pref


if __name__=='__main__':
    mode,tag=sys.argv[1:]
    if not __debug__ or mode not in ('after','installed') or not tag.startswith('compare87cut'):
        raise ValueError('stock or A009 PC profiles only')
    from functools import partial
    commands=live.Compare.commands[:3]+((21900000,'back','observe'),(23400000,'settled','end'))
    with patch.object(live,'source',partial(source,tag=tag)),patch.object(live.Compare,'commands',commands):
        live.run(mode,tag)
