"""Read only the current R14 enhanced journals, including their terminal completion checks."""
import json
import sys
from check_a011_pair import R14,HOME
from check_a011_lineage import read_receipt,verify_origin,prefix,lab,ORDER,SEED
from check_a011_r14_close import applied,cold,reread,LOG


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
            assert verified==got['completion']
            result.update(completion=verified,volume_sha256=raw['volume_sha256'])
        rows.append(result)
    return dict(version=R14,physical=False,release=False,profile='enhanced',cycle=cycle,
                origin=proof and proof['receipt'],rows=rows)


if __name__=='__main__':print(json.dumps(verify(*sys.argv[1:]),indent=2,allow_nan=False))
