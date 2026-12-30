"""Single-variable post-restore placement control. Existing journals opened read-only."""
from hashlib import sha256
import json
from check89_live import chain,lab,read_files,read_sectors,v,mount,config,PREF
from check89_layout import describe,relocate,runs,BLOCKS,DATA
from check96_acquisition import DOC,ROOT

CONTROL='Matched96A010UndoEnhanced26'
TEST='Matched97A010UndoLinear26'


def previous():
    f=ROOT/('rear96'+CONTROL)/('compare89sync'+CONTROL)/'input89.json'
    report=json.loads((DOC/('rear96'+CONTROL+'.json')).read_bytes())
    assert f.resolve(strict=True)==f and sha256(f.read_bytes()).hexdigest()==report['context']
    old=json.loads(f.read_bytes())
    assert old['mode']=='original' and old['layout_proof'] is None
    assert old['profile']=='normalenhanced' and old['files']==119 and len(old['runs'])==27
    return old


def expected_layout():
    result=json.loads((DOC/'rear97-layout.json').read_bytes())
    assert result['key']==TEST and result['control']==CONTROL and result['physical'] is False
    assert result['unchanged_files']==119 and result['mismatch_rejections']==6
    layout=result['layout']
    assert layout['sha256']=='cebb8bec8d6714dcc3b288806407f2177f825c662a03fb281482bdbff7ea04c3'
    assert layout['after']==[[322422,BLOCKS]]
    assert layout['allocation']=='a3658116f86eead04e3ea3560f79f8e35cc01d0da77b306530a5b7072e16154b'
    return layout


def same_input(meta,layout):
    old=previous()
    assert layout['mode']=='linear' and layout['files']==119
    assert layout['before']==old['runs'] and len(layout['after'])==1
    assert layout['after'][0][1]==BLOCKS
    assert not layout['ownership']['bad'] and not layout['ownership']['unowned']
    assert meta==dict(old,mode='linear',runs=layout['after'],layout_proof=layout)


def preflight():
    if not __debug__ or lab.disk_usage(lab.WORK).free<11<<30:
        raise ValueError('private RAM controls only')
    old=previous()
    js,app=chain('normalenhanced')
    assert [h for _,h in js]==old['pins'] and len(app)==119
    with (lab.hold(lab.STOCK,lab.MEDIA,js),lab.MEDIA.open('rb') as media,
          lab.STOCK.open('rb') as disk):
        ram=v.AppPartitionOverlay(media,disk)
        parts,before=read_sectors(ram,js)
        after,proof=relocate(ram,parts,before,'linear',app)
        layout=json.loads(json.dumps(proof))
        assert sha256(config(ram,parts,before)).hexdigest()==PREF
        assert config(ram,parts,before)==config(ram,parts,after)
        start=parts[0]['lba'][0]
        first,n=layout['after'][0]
        base=start+DATA+first-2
        for k in set(after)|set(before):
            if (not start+3072<=k<start+DATA and k!=start+layout['parent_sector']
                    and not base<=k<base+n):
                assert after.get(k)==before.get(k)
        for table,placement in ((before,'before'),(after,'after')):
            with mount(ram,parts,table,0) as fs:
                assert read_files(fs)==app
                assert [list(r) for r in runs(describe(fs)[0])]==layout[placement]
        candidate=dict(old,mode='linear',runs=layout['after'],layout_proof=layout)
        same_input(candidate,layout)
        for change in (dict(at=20000000),dict(pins=[]),dict(dispatcher=''),dict(runs=old['runs']),
                       dict(preference=''),dict(layout_proof=dict(layout,sha256=''))):
            try:
                same_input(dict(candidate,**change),layout)
            except AssertionError:
                continue
            raise AssertionError('mismatched candidate')
        return dict(physical=False,booted=False,control=CONTROL,key=TEST,unchanged_files=119,
                    mismatch_rejections=6,layout=layout)


if __name__=='__main__':
    print(json.dumps(preflight(),indent=2))
