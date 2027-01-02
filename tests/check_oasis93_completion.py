"""Read-only R15 .061 trial. A visible backup or identical FATs are not recovery proof."""
from hashlib import sha256
import json

from check_a011_cycle import lab, SEED, ORDER, read_disk
from check_a011_completion import cuts
from check_a011_manager_window import slot, ROOT, replay
from check_oasis93_stage import RUN, receipt
from check89_tail import analyze

COLD = 'ac14b988fe5e1b92aeeec7b47847ff589e35750c8ca656e23197853831d875d6'


def inspect(history, side):
    phase = side+'-applied'
    js = [SEED]+[(RUN/k/'writes.bin',history[k]['pin']) for k in ORDER[:ORDER.index(phase)+1]]
    return inspect_trace(history, side, js, RUN/phase/'oem.mmc')


def inspect_trace(history, side, js, trace):
    """Caller supplies the verified full journal prefix through this transaction."""
    phase = side+'-applied'
    item = history[phase]
    assert js[0] == SEED and js[-1] == (trace.parent/'writes.bin', item['pin'])
    assert trace.parent.name == phase and item['pin'] == item['tail']['journal']
    assert all(p.resolve(strict=True)==p for p,_ in js) and trace.resolve(strict=True)==trace
    tail = analyze(js,item['tail']['trace'])
    assert tail == item['tail'] and tail['same_chain_as_old_exe']
    assert history[side+'-cold']['raw'] == item['raw']
    assert history[side+'-cold']['cold_menu']
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(trace):
        assert lab.file_hash(trace) == tail['trace']
        before = read_disk(js[:-1])
        final = read_disk(js)
        heads = [slot(v,ROOT+2,7,'ucomh_new.exe') for v in (before,final)]
        assert sha256(final).hexdigest()==item['raw']['volume_sha256']
        # replay checks the VFAT name, both directory links, old and new
        # payloads, both cluster chains and the temporary .up name.
        result = replay(side,bytearray(before),trace,tail,item['raw']['volume_sha256'],heads)
        with trace.open('rb') as stream:
            # For a repeat the existing manager may span different FAT sectors.
            # Derive every expected command from its pre-update allocation.
            checks = cuts(before,stream,tail,repeat_side=side if 'first_return' in history else None)
        assert lab.file_hash(trace)==tail['trace'] and before==final
    assert checks[-1]['cmd']==result['commands']==item['completion']['commands']
    assert len(checks)-1==item['completion']['post_marker']
    assert [c['tail_closed'] for c in checks]==[False]*(len(checks)-1)+[True]
    # Distinguish orphaned allocations from the early, still live backup
    # directory entry and from a transient difference between FAT copies.
    equal = [c for c in checks[:-1] if c['fats_equal']]
    orphan = [c for c in equal if not c['backup_present']]
    assert orphan and all(c['outstanding'][0]==c['outstanding'][1]>0 for c in orphan)
    return dict(trace=tail['trace'], manager=result['window'], old_chain_exposed_as_backup=True,
                marker_absent=tail['deleted'], final_command=result['commands'],
                equal_but_incomplete=[c['cmd'] for c in equal],
                equal_without_backup_pending_clusters={str(c['cmd']):c['outstanding'][0] for c in orphan},
                cold_user_writes_after_menu=history[side+'-cold']['completion']['later_writes'])


def evidence():
    path = RUN/'restore-cold.json'
    if not __debug__ or path.resolve(strict=True)!=path or lab.file_hash(path)!=COLD:
        raise ValueError('fixed R15 Menu cycle only')
    history = json.loads(path.read_bytes())
    for k in ('pins','rollback_pins','version','profile','physical'):
        assert history[k]==receipt()[k]
    data = {side:inspect(history,side) for side in ('install','restore')}
    assert lab.file_hash(path)==COLD
    return dict(cold=COLD,physical=False,independent_recovery_proven=False,
                safe_to_remove_power=None,release=False,**data)


if __name__=='__main__':
    print(json.dumps(evidence(), indent=2))
