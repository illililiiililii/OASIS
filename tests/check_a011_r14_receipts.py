"""Read only the current R14 enhanced journals, including their terminal completion checks."""
import json
import sys
from check_a011_pair import R14,HOME
from check_a011_lineage import read_receipt,verify_origin,prefix,lab,ORDER,SEED
from check_a011_r14_close import applied,cold,reread,LOG


def verify_late_writes(root):
    """Retain the first failed cold capture. It is never an input to a later boot."""
    from check_a011_cold_settle import validate
    from check_a011_r14_close import closed
    failed=root/'restore-cold-rejected-late-writes'
    pins={'report.json':'54a6a1ba4ccc6afe14960b99d8f2e8a68ba7ccc8854462694dfb71a13305589e',
          'writes.bin':'302ada6b3a395d0ce495f7dcd500b2343fe655cd01b26b4c81613ba5aecda0a9'}
    for name,pin in pins.items():
        path=failed/name
        assert path.resolve(strict=True)==path and lab.file_hash(path)==pin
    bad=json.loads((failed/'report.json').read_bytes())
    marks=bad['stock_menu']
    a,b,c=marks['settings_observations']
    assert a['writes']==b['writes']==3389 and a['sha256']==b['sha256']!=c['sha256']
    assert b['ticks']==marks['settings_confirmed'] and closed(bad)==c['writes']==3393
    try:validate(marks)
    except ValueError as e:assert str(e)=='unconfirmed cold snapshot'
    else:raise ValueError('accepted the original late writes')
    return dict(pins=pins,accepted=False,late=c['writes']-b['writes'],ticks=c['ticks']-b['ticks'])


def verify(cycle,side):
    if not __debug__ or cycle not in ('cycle1','cycle2') or side not in ('install','restore'):
        raise ValueError('fixed R14 PC menu receipts only')
    root=HOME/f'{R14}-enhanced-{cycle}'
    if root.resolve(strict=True)!=root:raise ValueError('redirected input')
    js,proof=prefix(root,'enhanced',R14) if cycle=='cycle2' else ([SEED],None)
    prior=None
    rows=[]
    for action in ORDER[:ORDER.index(side+'-cold')+1]:
        row,pin=read_receipt(root,action,'enhanced',R14)
        verify_origin(row,proof)
        if prior:assert {k:v for k,v in row.items() if k!=action}==prior
        prior=row
        path=root/action
        got=row[action]
        journal=path/'writes.bin'
        assert journal.resolve(strict=True)==journal and lab.file_hash(journal)==got['pin']
        js.append((journal,got['pin']))
        assert got['overlay_sectors'][1]==0 and got['settings_count']==18
        assert set(got['changed_from_user_snapshot'])<={LOG}
        report=json.loads((path/'report.json').read_bytes())
        result={k:got[k] for k in ('pin','overlay_sectors','settings_count','app_count','changed_from_user_snapshot')}
        result.update(phase=action,receipt=pin)
        if action.endswith('prepared'):
            assert report['staged_usb']['files_verified']==44 and report['requested_stage_passed']
            result.update(verified=44)
        else:
            raw=got['raw']
            restored=action.startswith('restore')
            assert got['marker'] is None and raw['members']==got['app_count']==(119 if restored else 125)
            assert raw['differing']==(0 if restored else 18)
            if action.endswith('applied'):
                assert lab.file_hash(path/'oem.mmc')==got['tail']['trace']
                verified=applied(report,(path/'oem.serial.log').read_bytes(),got)
                result.update(media=got['media'],app_peak_bytes=got['budget']['0']['peak'])
                if restored:
                    from check_a011_cycle import verify_release
                    verify_release(path/'release.json',got['release'],got['tail']['trace'],R14)
                    result['release_until']=got['release']['until']
            else:
                previous=row[action.replace('cold','applied')]
                assert got['media']==previous['media'] and raw==previous['raw']
                verified=cold(report,got,reread(js))
                if restored or cycle=='cycle2':
                    marks=report['stock_menu']
                    poll=marks['settings_polled']
                    assert poll['writes']==verified['commands']
                    result['terminal_poll']=poll
                    result['deferrals']=marks.get('settings_deferred',[])
                    if cycle=='cycle1':result['rejected']=verify_late_writes(root)
                else:
                    assert lab.file_hash(path/'report.json')=='813212d44abb319daeac4760365160440e5dc6926b56eff66607057dba30344f'
            assert verified==got['completion']
            result.update(completion=verified,volume_sha256=raw['volume_sha256'])
        rows.append(result)
    return dict(version=R14,physical=False,release=False,profile='enhanced',cycle=cycle,
                origin=proof and proof['receipt'],rows=rows)


if __name__=='__main__':print(json.dumps(verify(*sys.argv[1:]),indent=2,allow_nan=False))
