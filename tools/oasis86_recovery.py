"""Offline APP package and interrupted-update checks. No writable media paths."""
import json
import re
from pathlib import Path

from gates45_check import baseline, PHASE
from gates47_results import compare_bytes, inventory, RB, MANAGER
from oasis61_field import _local, _read, LOG
from oasis77_field import LAB, WORK


def expected_state(entries, reference, marker):
    """Exact content and a definite absent marker. Unknown or malformed means stop."""
    return marker=='reported_absent' and entries==reference


def phase_report(root, phase, *, snapshot=None, edition=None):
    """A and B are separate PC copies of one inventory, not two runs."""
    if phase not in PHASE or not __debug__:
        raise ValueError('unrecognized stage')
    root=_local(root)
    copies=[_local(root/name)/LOG for name in ('A','B')]
    if copies[0].samefile(copies[1]) or any(
            {p.name for p in path.parent.iterdir()}!={LOG} for path in copies):
        raise ValueError('separate copies of one log only')
    raw=_read(copies[0])
    if (snapshot is not None and raw!=snapshot) or any(_read(x)!=raw for x in copies):
        raise ValueError('copy mismatch')
    ref=baseline()
    label=PHASE[phase]
    target=ref[label]
    stock_rb=True
    if edition in ('a011-r15-enhanced','a011-r16-enhanced','a011-r17-enhanced'):
        from oasis92_inventory import side93,side94,side95
        if label == 'a009_app':
            target = {'r15':side93,'r16':side94,'r17':side95}[edition.split('-')[1]]()
            label = edition
    elif edition == 'a011-r14-enhanced':
        from oasis92_inventory import enhanced
        profile = enhanced()
        if label == 'a009_app':
            target = profile
            stock_rb = False
            label = edition
    elif edition is not None:
        from oasis88_field import reference
        profile=reference(edition)
        if label=='a009_app':
            target=profile
            stock_rb=edition=='base'
            label='a010_'+edition
    report=compare_bytes(raw)
    rows=raw.decode('ascii').splitlines()
    if (re.search(rb'[^\x20-\x7e]',raw.replace(b'\r\n',b'')) or
            sum(r.startswith('SNAPSHOT ') for r in rows)!=1):
        raise ValueError('missing snapshot or invalid framing')
    scan,=[i for i,r in enumerate(rows) if r.startswith('BEFORE_APP_SCAN ')]
    summary,=[i for i,r in enumerate(rows) if r.startswith('APP_SUMMARY ')]
    entries=inventory(rows)
    if summary-scan!=1+len(entries) or not all(r.startswith('APP ') for r in rows[scan+1:summary]):
        raise ValueError('invalid inventory bounds')
    if (report['status']!='OK' or report['credential_name_count'] or
            not report['explorer_seen'] or report['rb_hash_match'] is not stock_rb or
            not expected_state(entries,target,'reported_absent') or
            sum(x.startswith('install.a_') for x in rows)!=1 or
            any(s.startswith(('UNREAD','END ','FAIL ','REG_LIMIT','CREDENTIAL_NAME')) for s in rows[:-1])):
        raise ValueError('inventory, credential, marker, or scan requires review')
    if any(_read(x)!=raw for x in copies):
        raise ValueError('unstable log')
    return dict(phase=phase,files=report['app']['files'],bytes=report['app']['bytes'],
                inventory=label,installation='HOLD',settings='independent_check_required')


def fault_matrix(before,after,archive,remove):
    """Deterministic logical fault injection, NOT a replay of the OEM write order."""
    if len(archive)!=len(set(archive)) or not remove.issubset(before):
        raise ValueError('unexpected file set')
    current=dict(before)
    tests=dict(incomplete=0,damaged=0,marker_required=0,wrong_hash=0)

    def check_cut():
        # An interrupted update with all target bytes still requires independent
        # marker removal and a new cold boot. Never clear the marker here.
        if any(expected_state(current,after,m) for m in ('present',None,'unknown')):
            raise ValueError('unresolved marker accepted')
        tests['marker_required' if expected_state(current,after,'reported_absent') else 'incomplete']+=1

    check_cut()
    for path in sorted(remove):
        del current[path]
        check_cut()
    for path,item in archive.items():
        current[path]=item
        check_cut()
        if item!=after.get(path):
            raise ValueError('archive content')
    if current!=after:
        raise ValueError('archive cannot reconstruct target')
    for path,item in current.items():
        trial=dict(current)
        del trial[path]
        if expected_state(trial,after,'reported_absent'):
            raise ValueError('absent file accepted')
        tests['damaged']+=1
        trial[path]=dict(item,sha256='0'*64)
        if expected_state(trial,after,'reported_absent'):
            raise ValueError('bad file accepted')
        tests['wrong_hash']+=1
    return tests


def packages():
    if not __debug__:
        raise ValueError('validation disabled')
    from oasis77_field import lab
    from oasis78_preflight import kits
    from gates44_media import validate_pins
    from gates45_package import DOC, EXTRA, config, members
    state=lab()
    media=kits()
    pins=json.loads((DOC/'oasis86/aac.json').read_bytes())['files']
    root=_local(WORK/'astra86/aac86a/USB')
    validate_pins(root,pins)
    media['AAC']=len(pins)
    ref=baseline()
    stock,aa=ref['stock_app'],ref['a009_app']
    if (len(stock)!=119 or len(aa)!=123 or aa.keys()-stock.keys()!=EXTRA or
            aa[MANAGER]==stock[MANAGER] or aa[RB]!=stock[RB]):
        raise ValueError('unrecognized baseline')
    for label,(folder,_) in LAB.items():
        root=_local(WORK/folder/'USB')
        returning=label!='A009'
        config(root/'GD13MY/install.ini',returning)
        archive=members(root)
        skip=label in ('A009','retain118')
        wanted=stock if returning else aa
        if archive!={p:x for p,x in wanted.items() if not skip or p!=RB}:
            raise ValueError('unexpected package contents')
        trials=fault_matrix(aa if returning else stock,wanted,archive,
                            EXTRA if returning else set())
        state[label].update(archive_files=len(archive),logical_faults=trials,
                      writes_rb=RB in archive,writes_manager=MANAGER in archive,
                      app_only_model='GD13MY',other_models='not_cleared')
    final=lab()
    if any(state[name]['manifest']!=entry['manifest'] for name,entry in final.items()):
        raise ValueError('package changed during review')
    return dict(media=media,packages=state,installation='HOLD',diagnostic_media_written=False)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase',choices=tuple(PHASE))
    p.add_argument('--copies',type=Path)
    a=p.parse_args()
    if bool(a.phase)!=bool(a.copies):
        p.error('specify both phase and copies, or neither')
    print(json.dumps(phase_report(a.copies,a.phase) if a.phase else packages(),indent=2))
