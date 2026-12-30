"""Same guidance pressure table after the synchronous PCM view change."""
import json
from pathlib import Path
from check96_drain import AudioPreemption,AHEAD,PAIR,DRAIN,trial,validate,FLAGS


def main():
    if not __debug__:
        raise ValueError('require checks')
    root=Path(__file__).resolve().parents[1]
    cases=json.loads((root/'docs/research/gd13my-hardware-acceleration/oasis91/drain96.json').read_bytes())
    arm=AudioPreemption()
    arm.run_arm('ce_flow94.c',*FLAGS,AHEAD,PAIR,DRAIN,'-DGUARDS94')
    assert len(cases)==36
    failed=[]
    for row in cases:
        wake,kind,n=row['wake'],row['kind'],row['amount']
        assert kind in ('HOLD95','REJECT94') and isinstance(n,int)
        data=trial(arm,wake,AHEAD,PAIR,DRAIN,'-DTRACE_BUSY96',f'-D{kind}={n}')
        status=validate(data[:31],wake,n if kind=='HOLD95' else 0)
        assert list(data[:15])==row['counts'] and data[31]==row['resumed']
        assert not status['driver_full'] and data[32:]==(0,)*12
        if status['accepted']!=40:
            failed.append((wake,kind,n))
        print(wake,kind,n,*data[:3],flush=True)
    assert sorted(failed)==[(48,'REJECT94',4),(48,'REJECT94',99)]
    print('36 matched, 34 completed, 2 unresolved',flush=True)


if __name__=='__main__':
    main()
