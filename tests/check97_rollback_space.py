"""Can a second stock RBMedia fit without releasing live files? Read-only PC journals."""
from hashlib import sha256
from itertools import groupby
import json
from struct import unpack_from

from check89_live import chain, lab, read_files, read_sectors, v, mount, config, PREF
from check89_layout import allocation_stats, describe, runs, BLOCKS, END, TARGET
from gates46_return import read_disk


def measure(fat, required):
    if required < 1:
        raise ValueError('invalid requirement')
    # Exclude the two reserved entries and all padding outside the data area.
    lengths = [sum(1 for _ in g) for free,g in groupby(fat,lambda x:x==0) if free]
    total = sum(lengths)
    longest = max(lengths, default=0)
    return dict(free=total, largest=longest, free_extents=len(lengths),
                remaining_if_staged=total-required, contiguous=longest>=required)


def overlap(fat, media, original):
    held=set(media)
    reuse=sum(c in held for c in original)
    free=sum(not fat[c] for c in original)
    assert not any(not fat[c] for c in held)
    return dict(media=reuse,other=len(original)-reuse-free,free=free)


def audit(profile):
    journals, expected = chain(profile)
    return inspect_overlay(journals,expected,original_stock=profile=='stock')


def inspect_overlay(journals,expected,*,original_stock=False,inspect_files=None):
    with (lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as media,
          lab.STOCK.open('rb') as disk):
        image=v.AppPartitionOverlay(media,disk)
        parts,delta=read_sectors(image,journals)
        assert sha256(config(image,parts,delta)).hexdigest()==PREF
        with mount(image,parts,delta,0) as fs:
            assert read_files(fs)==expected
            old=describe(fs)[0]
            if inspect_files is not None:
                inspect_files(fs,old)
        del delta
        data=read_disk(journals)
        assert unpack_from('<HBHB',data,11)==(512,1,3072,2)
        assert unpack_from('<I',data,36)[0]==4608 and len(data)==524288*512
        used=allocation_stats(data,END-2)
        assert used['bad']==used['unowned']==0
        fat=memoryview(data)[3072*512:7680*512].cast('I')
        assert all(fat[c]==n for c,n in zip(old[:-1],old[1:],strict=True))
        assert fat[old[-1]]&0xfffffff >= 0xffffff8
        space=measure(fat[2:END],BLOCKS)
        assert used['owned'] + space['free'] == END-2
        # Do not count any live media sectors as temporary space.
        original=range(14812,14812+BLOCKS)
        if original_stock:
            assert runs(old)==[(original.start,BLOCKS)]
        return dict(files=len(expected),media=expected[TARGET].hex(),runs=len(runs(old)),
                    original_range=overlap(fat,old,original),
                    clusters=len(old),last_journal=journals[-1][1],**space)


def report():
    if not __debug__ or lab.disk_usage(lab.WORK).free<11<<30:
        raise ValueError('offline checks required')
    assert not measure([1,1],1)['contiguous']
    assert measure([1,0,0],2)['contiguous']
    assert not measure([0,1,0],2)['contiguous']
    assert overlap([0,0,1,2,1,0],[3,4],range(2,6))==dict(media=2,other=1,free=1)
    rows={k:audit(k) for k in ('stock','base','normalbase','enhanced','normalenhanced',
                                              'select89','normalselect89','first89','normalfirst89')}
    for key in ('base','normalbase','normalenhanced','normalselect89','normalfirst89'):
        assert rows['stock']['media']==rows[key]['media']
    assert rows['select89']['media']==rows['first89']['media']
    assert rows['stock']['runs']==rows['base']['runs']==1 and rows['normalenhanced']['runs']==27
    return dict(physical=False,cluster_bytes=512,required=BLOCKS,live_files_released=0,rows=rows)


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
