"""Verify the preboot single-variable camera control on a private RAM overlay."""
import json

from check89_live import chain,lab,read_files,read_sectors,v,mount,config,PREF
from check89_layout import describe,runs,hot,TARGET
from check96_matched import check_pair,ROOT,MATCH96,MEDIA_CONTROL96,contact,STEPS
from check89_sync import PAINT,STATUS93


def validate():
    if not __debug__ or lab.disk_usage(lab.WORK).free<11<<30:
        raise ValueError('isolated preflight required')
    key=MEDIA_CONTROL96
    assert key not in PAINT and key not in STATUS93
    assert MATCH96[key]==('enhanced','media95','26','path') and contact(key)==STEPS[0][1]
    control='Matched96A010Enhanced26'
    prior=json.loads((ROOT/('rear96'+control)/('compare89sync'+control)/'input89.json').read_bytes())
    js,app=chain('enhanced')
    assert [h for _,h in js]==prior['pins']
    with (lab.hold(lab.STOCK,lab.MEDIA,js),lab.MEDIA.open('rb') as media,
          lab.STOCK.open('rb') as disk):
        image=v.AppPartitionOverlay(media,disk)
        parts,before=read_sectors(image,js)
        after,details,revised=hot(image,parts,before,app,mode='media95')
        assert len(app)==len(revised)==125 and {p for p in app if app[p]!=revised[p]}=={TARGET}
        assert config(image,parts,before)==config(image,parts,after)
        for table,expected in ((before,app),(after,revised)):
            with mount(image,parts,table,0) as fs:
                assert read_files(fs)==expected
                assert [list(r) for r in runs(describe(fs)[0])]==prior['runs']
        paired=dict(prior,mode='media95',layout_proof=details)
        check_pair(paired)
        for change in (dict(dispatcher=''),dict(runs=[]),dict(at=20000000),
                       dict(layout_proof=dict(details,renderer=True))):
            try:
                check_pair(dict(paired,**change))
            except AssertionError:
                continue
            raise AssertionError('mismatched control accepted')
        return dict(physical=False,booted=False,control=control,candidate=key,
                    modified_files=1,unchanged_files=124,cluster_runs=len(prior['runs']),
                    mismatch_rejections=4,layout=details)


if __name__=='__main__':
    print(json.dumps(validate(),indent=2))
