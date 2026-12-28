"""Add, never replace, the command-by-command OASIS 29 interlock."""
from pathlib import Path
import json,runpy,sys
from oasis27_trace import capture
from check89_early import Release,plan
from check89_factory_cycle import HOME,SEED,digest,selection


def prefix(args):
    if not __debug__:
        raise ValueError("rollback needs active interlocks")
    def opt(s):
        assert args.count(s)==1
        return args[args.index(s)+1]
    usb=Path(opt('--staged-usb'))
    profile=usb==HOME/'A010-select12pc-PC-HOLD'
    if profile and Path(opt('--frame')).parent.parent==HOME/'enhanced89slimW':
        profile='compact'
    elif profile and Path(opt('--frame')).parent.parent==HOME/'enhanced89firstW':
        profile='priority'
    work,folders,pins,_,_=selection(profile)
    assert __debug__ and work.resolve()==work
    cold=work
    if profile is False:
        from check89_stock_return import RETURN,COLD,commands
        assert digest(cold/'install-cold.json')==COLD
        work=RETURN
        assert work.resolve()==work
        assert json.loads((work/'consent.json').read_bytes())==commands(*folders)
    folder=work/'restore-applied'
    assert folder.resolve()==folder
    assert opt('--stop-after')=='applied' and '--volatile-writes' in args and '--staged-usb-32k' in args
    if (usb!=folders[1] or usb.resolve()!=usb or Path(opt('--frame'))!=folder/'oem.png'
            or Path(opt('--ram-journal'))!=folder/'writes.bin'):
        raise ValueError('incorrect rollback workspace binding')
    receipt=json.loads((work/'restore-prepared.json').read_bytes())
    assert receipt['pair']==[list(row) for row in pins] and receipt['physical'] is False
    steps=['install-prepared','install-applied','install-cold','restore-prepared']
    js=[SEED]+[((cold if step.startswith('install-') else work)/step/'writes.bin',receipt[step]['pin']) for step in steps]
    if profile is False:
        original=json.loads((cold/'install-cold.json').read_bytes())
        assert receipt==original|{'restore-prepared':receipt['restore-prepared']}
    assert [Path(args[i+1]) for i,v in enumerate(args) if v=='--update-journal']==[p for p,_ in js]
    manifest=folders[0]/'installed.json'
    assert digest(manifest)==pins[0][1]
    return folder,Release(plan(js,json.loads(manifest.read_bytes())))


if __name__=='__main__':
    folder,gate=prefix(sys.argv)
    with (folder/'oem.mmc').open('xb') as out:
        capture(out,checkpoint=gate)
        try:
            runpy.run_path('tools/av9_observe.py',run_name='__main__')
        except SystemExit as status:
            if status.code!=0:raise
        else:
            raise RuntimeError('missing explicit virtual observer exit status')
    assert gate.complete and sum(row['clusters'] for row in gate.report.values())==5687
    with (folder/'release.json').open('x') as f:
        json.dump(dict(events=gate.report,until=gate.released),f,indent=2)
