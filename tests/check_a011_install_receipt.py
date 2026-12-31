"""Summarize an already verified first menu installation. No boot, media or writes."""
import json
import sys
from check_a011_lineage import read_receipt,lab,ORDER
from check_a011_pair import HOME,R11,R12,R13,PROFILES


def summarize(profile,version):
    if not __debug__ or profile not in PROFILES or version not in (R11,R12,R13):
        raise ValueError('only fixed offline menu installations')
    root=HOME/f'{version}-{profile}-cycle1'
    if root.resolve(strict=True)!=root:raise ValueError('redirected installation')
    phases=ORDER[:3]
    report=dict(version=version,profile=profile,physical=False,cycle=1,restore_verified=False)
    prior=None
    for step in phases:
        receipt,_=read_receipt(root,step,profile,version)
        if prior is not None:assert prior=={k:v for k,v in receipt.items() if k!=step}
        prior=receipt
        row=receipt[step]
        journal=root/step/'writes.bin'
        assert journal.resolve(strict=True)==journal
        with lab.read_share(journal):
            assert lab.file_hash(journal)==row['pin']
            size=journal.stat().st_size
        assert row['settings_count']==18 and set(row['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'}
        prepared=step==phases[0]
        assert row['app_count']==(119 if prepared else 125)
        assert row['marker']==('01' if prepared else None)
        keys=('pin','overlay_sectors','app_count','marker','settings_count','changed_from_user_snapshot')
        report[step]={k:row[k] for k in keys}
        if step==phases[-1]:
            assert row['cold_menu'] is True and not row['overlay_sectors'][0]
            report[step]['cold_menu']=True
        report[step]['journal_bytes']=size
    applied,cold=receipt[phases[1]],receipt[phases[2]]
    assert cold['raw']==applied['raw'] and cold['media']==applied['media']
    assert cold['raw']['members']==125
    tail=applied['tail']
    trace=root/phases[1]/'oem.mmc'
    assert trace.resolve(strict=True)==trace and lab.file_hash(trace)==tail['trace']
    assert tail['journal']==applied['pin'] and tail['same_chain_as_old_exe']
    steps=tail['steps']
    commands=[s['cmd'] for s in steps]
    assert len(commands)==21 and commands==sorted(set(commands)) and commands[0]>tail['deleted']
    menu=root/phases[2]/'oem.png'
    assert menu.resolve(strict=True)==menu
    return dict(report,media=cold['media'],after_marker=dict(deleted=tail['deleted'],
                count=len(steps),last=commands[-1],same_chain=tail['same_chain_as_old_exe']),
                raw_and_media_unchanged_on_cold=True,menu_png_sha256=lab.file_hash(menu))


if __name__=='__main__':
    if len(sys.argv)!=3:raise ValueError('profile and revision required')
    print(json.dumps(summarize(*sys.argv[1:]),indent=2,allow_nan=False))
