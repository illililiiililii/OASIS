"""Check the original six normal-menu receipts and distinguish APP space from interlock margin."""
import json
import sys
from check_a011_cycle import verify_release
from check_a011_lineage import read_receipt,ORDER,lab,audit_start,verify_origin
from check_a011_pair import HOME,R6,R12,R13,PROFILES
from oasis29_interlock import END,LIMIT,FLOOR


def space(raw,budget,previous):
    if raw['cluster_bytes']!=512 or raw['data_capacity_bytes']!=(END-2)*512:
        raise ValueError('unknown APP geometry')
    def pair(field):
        values=raw[field+'_used_bytes']
        if len(values)!=2 or any(type(n)!=int or n<0 or n%512 for n in values):
            raise ValueError('unaligned APP volume')
        if field!='peak' and values[0]!=values[1]:
            raise ValueError('inconsistent endpoint')
        return max(values)
    first,peak,last=(pair(k) for k in ('initial','peak','final'))
    if (previous is not None and first!=previous) or peak<max(first,last):
        raise ValueError('discontinuous APP allocation')
    remaining=raw['data_capacity_bytes']-peak
    margin=(LIMIT-2-FLOOR)*512-peak
    if margin<0 or budget!=dict(peak=peak,min_free=remaining,final=last,writes=raw['observed_sector_writes']):
        raise ValueError('invalid interlock budget')
    return dict(initial=first,peak=peak,final=last,volume_free_at_peak=remaining,
                margin_above_floor_at_peak=margin,final_free=raw['data_capacity_bytes']-last,
                final_allowance_clusters=LIMIT-2-last//512)


def tie_completion(check,phase,pin,raw):
    """Do not mix a cold menu with a different observation of the same file set."""
    steps=check['observations']
    if (check['side']+'-cold'!=phase or check['cold_receipt']!=pin or
            check['physical'] is not False or check['cycle']!=2 or
            check['virtual_completion'] is not True or check['physical_power_cut_verified'] is not False or
            check['members']!=raw['members'] or check['volume']!=raw['volume_sha256'] or not steps or
            any(row['tail_closed'] for row in steps[:-1]) or steps[-1]['tail_closed'] is not True or
            steps[-1]['outstanding']!=[0,0] or not steps[-1]['fats_equal'] or steps[-1]['backup_present']):
        raise ValueError('mismatched menu completion')


def summarize(profile,version,cycle='cycle1'):
    if not __debug__ or profile not in PROFILES or version not in (R6,R12,R13):
        raise ValueError('reviewed PC receipts only')
    root,_,proof,initial=audit_start(profile,version,cycle)
    if root.resolve(strict=True)!=root:raise ValueError('original cycle required')
    prior=None
    last=None if initial is None else initial['owned']*512
    history={}
    for phase in ORDER:
        receipt,digest=read_receipt(root,phase,profile,version)
        verify_origin(receipt,proof)
        if prior is not None:assert prior=={k:v for k,v in receipt.items() if k!=phase}
        prior=receipt
        row=receipt[phase]
        journal=root/phase/'writes.bin'
        assert journal.resolve(strict=True)==journal
        with lab.read_share(journal):assert lab.file_hash(journal)==row['pin']
        count=125 if phase in ('install-applied','install-cold','restore-prepared') else 119
        assert row['app_count']==count and row['settings_count']==18
        assert set(row['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'}
        assert row['marker']==('01' if phase.endswith('prepared') else None)
        report={k:row[k] for k in ('pin','app_count','settings_count','changed_from_user_snapshot','marker','overlay_sectors')}
        history[phase]=report
        if phase.endswith('cold'):
            prev=receipt[phase.replace('cold','applied')]
            assert row['cold_menu'] is True and not row['overlay_sectors'][0]
            assert row['raw']==prev['raw'] and row['media']==prev['media']
            if proof:
                tie_completion(history[phase.replace('cold','applied')]['completion'],phase,digest,row['raw'])
            menu=root/phase/'oem.png'
            assert menu.resolve(strict=True)==menu
            report['menu_sha256']=lab.file_hash(menu)
            continue
        cap=root/phase/'capacity.json'
        assert cap.resolve(strict=True)==cap
        report['space']=space(json.loads(cap.read_bytes())['0'],row['budget']['0'],last)
        last=report['space']['final']
        if phase.endswith('prepared'):
            assert last==report['space']['initial']+512
            continue
        assert row['raw']['members']==count and row['raw']['owned']*512==last
        assert row['media']['free']==report['space']['final_allowance_clusters']
        report['media_runs']=row['media']['runs']
        trace=root/phase/'oem.mmc'
        tail=row['tail']
        assert trace.resolve(strict=True)==trace and lab.file_hash(trace)==tail['trace']
        assert tail['journal']==row['pin'] and tail['same_chain_as_old_exe']
        cmds=[s['cmd'] for s in tail['steps']]
        count=21
        if cycle=='cycle2':
            from check_a011_completion import inspect
            verified=inspect(version,phase.split('-')[0],cycle)
            assert verified['trace']==tail['trace'] and verified['volume']==row['raw']['volume_sha256']
            count=len(verified['observations'])-1
            assert verified['first_return']==proof and verified['version']==version
            report['completion']=verified
        assert cmds==list(range(tail['deleted']+1,tail['deleted']+count+1))
        report['after_marker']=dict(deleted=tail['deleted'],count=len(cmds),last=cmds[-1])
        if phase=='restore-applied':
            assert row['raw']['differing']==0
            release=row['release']
            verify_release(root/phase/'release.json',release,tail['trace'],version)
            report['release']=dict(files=len(release['events']),until=release['until'],
                                   clusters=sum(x['clusters'] for x in release['events'].values()))
    assert ORDER[-1]=='restore-cold'
    return dict(profile=profile,version=version,cycle=int(cycle[-1]),physical=False,receipt=digest,
                **({'first_return':proof} if proof else {}),
                history=history,allocation_delta=last-history[ORDER[0]]['space']['initial'],
                app_clusters=END-2,conservative_limit=LIMIT-2,floor_clusters=FLOOR)


if __name__=='__main__':
    if len(sys.argv) not in (3,4):raise ValueError('profile and revision required')
    print(json.dumps(summarize(*sys.argv[1:]),indent=2))
