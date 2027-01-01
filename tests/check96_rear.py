"""Recheck PC52 and stock-layout controls at fixed contacts. No change to device time or pixels."""
import json
from pathlib import Path
import sys
from time import perf_counter_ns,thread_time_ns
from unittest.mock import patch


def boot(key):
    import check89_live as live
    import check89_sync as scenarios
    from check89_inputs import DESKTOP_CONTACT93
    from oasis92_preference import LocalThread
    if (not __debug__ or LocalThread().masks()!=(0xf00,4095) or
            key not in ('Desktop93Base20','Desktop95Media20','Desktop93Base26','Desktop95Media26',*scenarios.MATCH96)):
        raise ValueError('isolated camera cold boot only')
    assert scenarios.contact(key)==DESKTOP_CONTACT93
    if key in scenarios.MATCH96:
        assert key not in scenarios.STATUS93 and key not in scenarios.PAINT
        if key==scenarios.LINEAR97:
            from check97_rollback_layout import TEST,expected_layout
            assert key==TEST and scenarios.PROFILES[key]==('normalenhanced','linear','26','path')
            expected_layout()
        elif key in scenarios.RAM_TAIL14:
            from check_a011_camera import repeat14_ready
            assert scenarios.PROFILES[key]==('a011r14-enhanced-repeat-undo','tail14','26','path')
            repeat14_ready()
        elif key in scenarios.EARLY13:
            assert scenarios.PROFILES[key]==scenarios.EARLY13[key]
            assert scenarios.PROFILES[key][1:]==('original','20','path')
        elif key==scenarios.MEDIA_CONTROL96:
            assert scenarios.PROFILES[key]==('enhanced','media95','26','path')
        else:
            assert scenarios.PROFILES[key][1:]==('original','26','path')
    dest=Path(__file__).resolve().parents[2]/'Workspace/astra92'/('rear96'+key)
    if dest.resolve()!=dest or dest.exists():
        raise ValueError('fresh folder required')
    if key==scenarios.A011_REPEAT_REAR:
        from check_a011_camera import repeat_ready
        repeat_ready()
    if key==scenarios.R14_REPEAT_REAR:
        from check_a011_camera import repeat14_ready
        repeat14_ready()
    if key==scenarios.R14_REINSTALL:
        from check_a011_camera import reinstall_ready
        reinstall_ready()
    dest.mkdir()
    frames=[]
    edges=[]
    original=live.Origin89.capture
    def capture(g,op):
        def point():
            return dict(tick=g.clock_ticks(),ready=bool(g.navigation_ready),
                        host=perf_counter_ns(),cpu=thread_time_ns())
        edges.append(dict(op=op,**point()))
        original(g,op)
        if op!='rear':
            return
        engine=g.rear_camera.frame_observer.run
        prior=engine.record
        def mark(kind,**fields):
            if kind=='camera75':
                frames.append(dict(seq=fields['seq'],edge=fields['edge'],**point()))
            prior(kind,**fields)
        engine.record=mark
    with patch.object(live,'ROOT',dest),patch.object(live.Origin89,'capture',capture):
        scenarios.main(key)
    folder=dest/('compare89sync'+key)
    with (folder/'timing96.json').open('x') as f:
        json.dump(dict(edges=edges,frames=frames),f)
    original_rows=[r for r in map(json.loads,(folder/'rear86.jsonl').read_bytes().splitlines())
                   if r['event']=='camera75']
    assert len(frames)==len(original_rows)>=16
    assert all((a['tick'],a['seq'],a['edge'])==(b['ticks'],b['seq'],b['edge'])
               for a,b in zip(frames,original_rows,strict=True))
    assert [r['op'] for r in edges]==['rear','clear','end']
    print('matched edges recorded',key,len(frames))


if __name__=='__main__':
    boot(*sys.argv[1:])
