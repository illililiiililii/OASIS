"""Add, never replace, the command-by-command OASIS 29 interlock."""
from pathlib import Path
import json,runpy,sys
from oasis27_trace import capture
from check89_early import Release,plan
from check89_factory_cycle import WORK,FOLDERS,PINS,SEED,digest


def prefix(args):
    def opt(s):
        assert args.count(s)==1
        return args[args.index(s)+1]
    assert __debug__ and WORK.resolve()==WORK
    folder=WORK/'restore-applied'
    assert folder.resolve()==folder
    assert opt('--stop-after')=='applied' and '--volatile-writes' in args and '--staged-usb-32k' in args
    assert Path(opt('--frame'))==folder/'oem.png' and Path(opt('--staged-usb'))==FOLDERS[1]
    assert Path(opt('--ram-journal'))==folder/'writes.bin'
    receipt=json.loads((WORK/'restore-prepared.json').read_bytes())
    assert receipt['pair']==[list(row) for row in PINS] and receipt['physical'] is False
    steps=['install-prepared','install-applied','install-cold','restore-prepared']
    js=[SEED]+[(WORK/step/'writes.bin',receipt[step]['pin']) for step in steps]
    assert [Path(args[i+1]) for i,v in enumerate(args) if v=='--update-journal']==[p for p,_ in js]
    manifest=FOLDERS[0]/'installed.json'
    assert digest(manifest)==PINS[0][1]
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
