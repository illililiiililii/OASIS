"""Read-only ownership map for the factory media range. No FAT repair or file moves."""
from collections import Counter
import json

from check101_space import DOC, BLOCKS, TARGET, RUN, source, review, inspect_overlay, lab
from check97_rollback_space import chain
from check89_candidate import REPLACED, OWNED
from oasis58_av import STOCK
from oasis101_origin import ORIGIN, compare_origin


def inspect(js,expected,ref):
    result={}
    def owners(fs,media):
        assert len(media)==len(ORIGIN) and len(set(media))==BLOCKS
        seen=set()
        totals=Counter()
        for directory,paths in ((True,['/',*fs.walk.dirs('/')]),(False,fs.walk.files('/'))):
            for path in paths:
                key=path.casefold()
                node=fs._get_dir_entry(path)
                root=node.get_cluster()
                ids=list(fs.fs.get_cluster_chain(root)) if root else []
                assert len(ids)==len(set(ids)) and seen.isdisjoint(ids)
                seen.update(ids)
                if directory:
                    group='directories'
                elif key==TARGET:
                    assert list(media)==ids
                    group='media'
                elif key in OWNED:
                    group='owned'
                elif key in REPLACED:
                    group='replaced'
                else:
                    group='retained_other'
                totals[group]+=sum(c in ORIGIN for c in ids)
        result.update(compare_origin(expected,media))
        result.update(occupied=dict(totals),free=sum(c not in seen for c in ORIGIN))
        assert sum(totals.values())+result['free']==BLOCKS
    observed=inspect_overlay(js,expected,inspect_files=owners)
    assert observed==ref
    region=observed['original_range']
    assert result['occupied']['media']==region['media'] and result['free']==region['free']
    exact=result['same_offset']==BLOCKS and observed['media']==STOCK
    assert result['stock_bytes']==(observed['media']==STOCK)
    assert result['preserves_factory_position']==exact
    result.update(media_runs=observed['runs'])
    return result


def run():
    if not __debug__ or RUN.resolve()!=RUN or lab.disk_usage(lab.WORK).free<14<<30:
        raise ValueError('private journals only')
    old=json.loads((DOC/'rear97-space.json').read_bytes())['rows']
    out={k:inspect(*chain(k),old[k]) for k in ('stock','base','normalbase','enhanced','normalenhanced')}
    two=json.loads((DOC/'rear100-cold.json').read_bytes())
    js,_=source('enhanced')
    assert len(js)==7 and js[-1][1]==two['first_return']
    for k in ('install-prepared','install-applied','install-cold'):
        p=RUN/k/'writes.bin'
        assert p.resolve(strict=True)==p and lab.file_hash(p)==two[k]['pin']
        js.append((p,two[k]['pin']))
    latest=json.loads((DOC/'rear101-space.json').read_bytes())['rows'][-1]['observed']
    out['second_enhanced']=inspect(js,review('enhanced'),latest)
    assert [k for k,x in out.items() if x['preserves_factory_position']]==['stock','base','normalbase']
    assert out['normalenhanced']['factory_files'] and out['normalenhanced']['stock_bytes']
    assert [k for k,x in out.items() if x['comparable']]==['stock','normalbase']
    return dict(physical=False,read_only=True,origin=ORIGIN.start,clusters=BLOCKS,profiles=out)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
