"""A011 read-only OEM USB window and pre-write restore interlock."""
import json
from pathlib import Path
import runpy
import sys

from check89_window_oem import HOME,OPS,STOCK,MEDIA,BUILD,OEM,REPLAY,arm
from check89_early import Release,plan
from check87_cycle import SEED,lab
from check_a011_readback import record,REVISIONS
from oasis27_trace import capture
from stage_gd13my_media import digest


def args_for(args):
    if not __debug__ or args[1]!=str(OPS) or OPS.resolve()!=OPS:
        raise ValueError('fixed observer required')
    def value(name):
        assert args.count(name)==1
        return args[args.index(name)+1]
    path=Path(value('--frame')).parent
    assert path.resolve(strict=True)==path and path.name in ('install-prepared','restore-prepared','restore-applied')
    if path.parent==HOME/'A011-R17P-enhanced-cycle1':
        from check_oasis96_stage import receipt
        assert path.name=='install-prepared'
        data=receipt()
        version,profile=data['version'],data['profile']
    elif path.parent in (HOME/'A011-R17-enhanced-cycle1',HOME/'A011-R17-enhanced-cycle2'):
        from check_oasis95_stage import receipt
        data=receipt()
        version,profile=data['version'],data['profile']
    elif path.parent==HOME/'A011-R16-enhanced-cycle1':
        from check_oasis94_stage import receipt
        data=receipt()
        version,profile=data['version'],data['profile']
    elif path.parent in (HOME/'A011-R15-enhanced-cycle1',HOME/'A011-R15-enhanced-cycle2'):
        from check_oasis93_stage import receipt
        data=receipt()
        version,profile=data['version'],data['profile']
    else:
        (version,profile),=[(v,p) for v in REVISIONS for p in ('base','enhanced')
                            if path.parent==HOME/f'{v}-{p}-cycle1' or
                            (v in lab.A011_REPEAT and path.parent==HOME/f'{v}-{p}-cycle2')]
        data=record(profile,version)
    restoring=path.name.startswith('restore-')
    usb=HOME/(data['rollback'] if restoring else f'{version}-{profile}-PC-HOLD')
    assert Path(value('--staged-usb'))==usb and usb.resolve()==usb
    assert digest(usb/'manifest.json')==(data['rollback_pins'] if restoring else data['pins'])[0]
    assert Path(value('--disk'))==STOCK and Path(value('--media'))==MEDIA
    limit='3600' if version in ('A011-R15','A011-R16','A011-R17','A011-R17P') and path.name.endswith('prepared') else '3000'
    assert value('--seconds')==limit and value('--stop-after')==path.name.split('-')[1]
    assert Path(value('--usb-disk'))==BUILD/'oem-full-execution/stock-usb.img'
    assert args.count('--volatile-writes')==args.count('--staged-usb-32k')==1
    assert Path(value('--trace-installer'))==OEM/'install.exe'
    assert Path(value('--ram-journal'))==path/'writes.bin'
    if path.name.endswith('prepared'):
        assert value('--boot-clock-mhz')=='4.5' and '--attach-after-registration' in args
        assert Path(value('--ui-replay'))==(path.parent/'consent.json' if restoring else REPLAY)
    else:
        assert value('--boot-clock-mhz')=='32' and '--ui-replay' not in args
    return path,profile,data,version


def gate_for(path,profile,data,version):
    up=HOME/f'{version}-{profile}-PC-HOLD'
    prior=json.loads((path.parent/'restore-prepared.json').read_bytes())
    assert prior['version']==version and prior['profile']==profile
    assert prior['pins']==data['pins'] and prior['physical'] is False
    assert prior['rollback_pins']==data['rollback_pins']
    manifest=up/'installed.json'
    assert digest(manifest)==data['pins'][1]
    js=[SEED]+[(path.parent/k/'writes.bin',prior[k]['pin']) for k in
                ('install-prepared','install-applied','install-cold','restore-prepared')]
    if path.parent.name.endswith('-cycle2'):
        from check_a011_lineage import prefix
        first,proof=prefix(path.parent,profile,version)
        assert prior['first_return']==proof
        js=first+js[1:]
    assert [Path(sys.argv[i+1]) for i,s in enumerate(sys.argv) if s=='--update-journal']==[p for p,_ in js]
    side=version in ('A011-R15','A011-R16','A011-R17')
    gate=Release(plan(js,json.loads(manifest.read_bytes()),side93=side),side93=side)
    if side:
        from oasis_a011_release import require_side93
        require_side93({k:dict(clusters=len(v['chain'])) for k,v in gate.owners.items()})
    assert sum(len(row['chain']) for row in gate.owners.values())==data['owned_clusters']
    return gate


if __name__=='__main__':
    path,profile,data,version=args_for(sys.argv)
    if path.name.endswith('prepared'):
        arm(None)
        runpy.run_path('tools/av9_observe.py',run_name='__main__')
    else:
        gate=gate_for(path,profile,data,version)
        with (path/'oem.mmc').open('xb') as out:
            capture(out,checkpoint=gate)
            try:
                runpy.run_path('tools/av9_observe.py',run_name='__main__')
            except SystemExit as status:
                if status.code!=0:raise
            else:
                raise RuntimeError('missing explicit virtual observer exit status')
        assert gate.complete and sum(row['clusters'] for row in gate.report.values())==data['owned_clusters']
        with (path/'release.json').open('x') as out:
            json.dump(dict(events=gate.report,until=gate.released),out,indent=2)
