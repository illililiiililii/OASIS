"""One guarded, virtual-only A011 normal menu step. Keep every journal."""
import json
import sys

from check_a011_pair import folder, HOME, VERSION, R4, R5, R6, R7, R8, R9, R10, R11, R12, PROFILES, selection, OWNED
from oasis_a011_release import expected_total
from check_a011_readback import record,check,REVISIONS
from check89_minimal import commands
from check87_cycle import SEED, setup, observe, lab
from check87_audit import check_step
from check98_repeat import ORDER,media
from check89_tail import analyze
from check89_early import audit_applied
from gates46_return import ROOT as EXISTING
from gates46_resume import read_disk
from av9_inventory import snapshot


def verify_release(path,proof,trace,version=VERSION):
    """Require the pre-write observer and the independent MMC replay to agree."""
    if not __debug__ or path.resolve(strict=True)!=path or path.name!='release.json':
        raise ValueError('original virtual restore observer receipt required')
    if proof.get('trace')!=trace or set(proof)!={'trace','events','until'}:
        raise ValueError('wrong restore trace')
    expected={k:proof[k] for k in ('events','until')}
    events=proof['events']
    if (version not in REVISIONS or set(events)!=OWNED or
            sum(v['clusters'] for v in events.values())!=expected_total(version) or
            proof['until']!=max(max(v['fat1'],v['fat2']) for v in events.values())):
        raise ValueError('incomplete A011 release')
    from oasis_a011_release import require_chains
    require_chains(version,events)
    live=json.loads(path.read_bytes())
    if json.dumps(live,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError('live release disagrees with independent replay')


def validate(run,action,js,stock,target,prior):
    side,step=action.split('-')
    expected=target if ORDER.index(action) in (1,2,3) else stock
    offset=len(ORDER) if run.name.endswith('-cycle2') else 0
    assert len(js)==2+offset+ORDER.index(action)
    got=check_step(run/action,js,expected,prior,step)
    assert got['settings_count']==18 and set(got['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'}
    if step!='prepared':
        with lab.hold(lab.STOCK,lab.MEDIA,js):
            got['raw']=snapshot(read_disk(js),'apply' if side=='install' else 'rollback',stock,target)
        assert got['raw']['members']==len(expected)
        got['media']=media(js,expected)
    if step=='applied':
        trace=lab.file_hash(run/action/'oem.mmc')
        got['tail']=analyze(js,trace)
        if side=='restore':
            version,profile,cycle=run.name.rsplit('-',2)
            assert profile in PROFILES and cycle in ('cycle1','cycle2')
            if version in ('A011-R15','A011-R16','A011-R17'):
                from oasis_a011_release import require_side93
                from check_oasis93_stage import RUN
                assert run in (RUN,HOME/'A011-R15-enhanced-cycle2',HOME/'A011-R16-enhanced-cycle1',HOME/'A011-R17-enhanced-cycle1',HOME/'A011-R17-enhanced-cycle2')
                proof=got['release']=audit_applied(js,target,trace,side93=True)
                require_side93(proof['events'])
                assert proof['trace']==trace and proof['until']==max(
                    max(v['fat1'],v['fat2']) for v in proof['events'].values())
                assert json.loads((run/action/'release.json').read_bytes())=={
                    k:proof[k] for k in ('events','until')}
            else:
                got['release']=audit_applied(js,target,trace)
                verify_release(run/action/'release.json',got['release'],trace,version)
    if run.name.rsplit('-',2)[0] in ('A011-R14','A011-R15','A011-R16','A011-R17','A011-R17P') and step in ('applied','cold'):
        from check_a011_r14_close import applied,cold,reread
        detail=json.loads((run/action/'report.json').read_bytes())
        if step=='applied':
            got['completion']=applied(detail,(run/action/'oem.serial.log').read_bytes(),got)
        else:
            got['completion']=cold(detail,got,reread(js))
    return json.loads(json.dumps(got))


def replay_steps(dest,phases,js,report,stock,target,prior):
    """Reconstruct every intermediate state, including the pre-write release proof."""
    for previous in phases:
        receipt=dest/(previous+'.json')
        journal=dest/previous/'writes.bin'
        assert all(p.resolve(strict=True)==p for p in (receipt,journal))
        js.append((journal,lab.file_hash(journal)))
        report[previous]=validate(dest,previous,js,stock,target,prior)
        assert json.loads(receipt.read_bytes())==report


def first_return(dest,playback,js,report,stock,target,prior):
    """Append the actual prior six journals. Never start again from a compact stock seed."""
    from check_a011_lineage import evidence
    assert dest==HOME/f"{report['version']}-{report['profile']}-cycle1"
    assert js==[SEED] and not any(name in report for name in ORDER)
    consent=dest/'consent.json'
    assert consent.resolve(strict=True)==consent and json.loads(consent.read_bytes())==playback
    replay_steps(dest,ORDER,js,report,stock,target,prior)
    cold=report['restore-cold']
    applied=report['restore-applied']
    assert cold['raw']==applied['raw'] and cold['media']==applied['media']
    assert len(js)==7 and cold['app_count']==len(stock)==119 and cold['cold_menu']
    assert not cold['overlay_sectors'][0] and cold['marker'] is None
    receipt=dest/'restore-cold.json'
    with lab.read_share(receipt):
        assert json.loads(receipt.read_bytes())==report
        return evidence(report,lab.file_hash(receipt),js)


def run(profile,action,version=VERSION,cycle='cycle1'):
    preflight=action=='preflight' and cycle=='cycle2'
    if (not __debug__ or version not in REVISIONS or profile not in PROFILES or
            cycle not in ('cycle1','cycle2') or (not preflight and action not in ORDER) or
            (cycle=='cycle2' and version not in lab.A011_REPEAT)):
        raise ValueError('one named PC profile and one normal menu step required')
    dest=HOME/f'{version}-{profile}-{cycle}'
    if dest.resolve()!=dest or (not preflight and (
            dest.exists()!=(action!=ORDER[0]) or (dest/action).exists())):
        raise ValueError('refuse duplicate, missing or redirected phase')
    assert not (dest/(action+'.json')).exists()
    assert EXISTING.resolve()==EXISTING and EXISTING.is_dir() and lab.disk_usage(HOME).free>14<<30
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    data=record(profile,version)
    roots=selection(profile=='enhanced')[1]
    playback=commands(*roots)
    stock,target=({k:bytes.fromhex(d) for k,d in files.items()} for files in check(profile,version))
    print(version,'pair reread',profile,len(stock),len(target),flush=True)
    js=[SEED]
    prior,seed=observe(js,stock)
    assert seed['settings']==18 and seed['marker'] is None
    report=dict(version=version,profile=profile,physical=False,seed=seed,
                pins=data['pins'],rollback_pins=data['rollback_pins'])
    if cycle=='cycle2':
        report['first_return']=first_return(HOME/f'{version}-{profile}-cycle1',
                                            playback,js,report.copy(),stock,target,prior)
        if preflight:
            print(json.dumps(report['first_return'],sort_keys=True),flush=True)
            return
    replay_steps(dest,ORDER[:ORDER.index(action)],js,report,stock,target,prior)
    replay=dest/'consent.json'
    if action==ORDER[0]:
        dest.mkdir()
        if version=='A011-R14':
            from check_a011_r14_stage import compress_empty
            compress_empty(dest)
        with replay.open('x') as out:json.dump(playback,out,indent=2)
    assert replay.resolve(strict=True)==replay and json.loads(replay.read_bytes())==playback
    lab.RUN=dest
    side,step=action.split('-')
    restore=side=='restore'
    old=lab.RESTORE_UI
    if restore:lab.RESTORE_UI=replay
    try:
        lab.phase(action,js,None if step=='cold' else step,
                  roots[1] if restore else folder(profile,version),restore=restore)
    finally:
        lab.RESTORE_UI=old
    report[action]=validate(dest,action,js,stock,target,prior)
    with (dest/(action+'.json')).open('x',encoding='utf8') as out:json.dump(report,out,indent=2)
    print('Verified',profile,action,report[action]['pin'],flush=True)


if __name__=='__main__':
    run(*sys.argv[1:])
