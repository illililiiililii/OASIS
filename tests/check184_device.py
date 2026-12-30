"""Integrated prompt-gap profile, before and after camera handoff. Temporary builds only."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check158_device import ROOT,build,ce

PRIOR='631fb13bebf47a39bbf22f41d4de0e57fe2f7d46'


def compare():
    if not __debug__:
        raise ValueError('checked builds required')
    compile_ce=ce.build
    def integrated(*args,**kwargs):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert ce.ROOT!=ROOT and path.resolve()==path and ce.ROOT.parent==Path(tmp)
        if baseline:
            path.write_bytes(subprocess.check_output(
                ['git','show',PRIOR+':src/ce/ce_aa_projection.c'],cwd=ROOT))
        meta=compile_ce(*args,**kwargs,join_20=True,pair_multiblock=True,media_burst=True,
                        pcm_window=True,contact_release=True,media_rejoin=True,ordered_return=True,
                        prompt_gap=True)
        row=meta['i30usb.dll']
        assert row['media_rejoin'] and row['ordered_return'] and row['prompt_gap_ms']==400
        return meta
    results=[]
    with TemporaryDirectory() as tmp, patch.object(ce,'build',integrated):
        for baseline in (True,False):
            results.append(build(Path(tmp)/('before' if baseline else 'after'),False,route_status=True))
    old,new=results
    assert old[1:]==new[1:] and len(new[3])==26
    assert [k for k in old[0] if old[0][k]!=new[0][k]]==['i30usb.dll']
    return dict(physical=False,installed=False,release=False,identity=False,reference=PRIOR,
                ordered_return=True,media_rejoin=True,prompt_gap_ms=400,before=old[0],after=new[0],
                same_imports=len(new[1]),exports=new[2],usb_cases=sorted(new[3]),controls=10)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
