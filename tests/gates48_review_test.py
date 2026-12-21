"""Copied .061 fixture and controlled variations. Never read a physical drive."""
import json
from gates47_media import ROOT
from gates47_results import BASE
from gates48_review import review


def test_review():
    data=(ROOT/'probe3/4000.usb').read_bytes()
    result=review(data)
    assert result['installation']=='HOLD' and result['status']=='PARTIAL'
    assert result['flags']==['partial','stock_inventory_unconfirmed','utc_invalid_or_unset']
    assert result['ramfs']['free']==946176 and result['volumes']['DiskA']['block']==512
    assert result['timer']['qpc_hz']==32768 and result['timer']['probe_quantum_ms']==40
    rows=json.loads(BASE.read_bytes())['stock_app']
    inventory=[]
    for path,v in rows.items():
        name=path.replace('/','\\')
        inventory.append(f"APP \\DiskA{name} size={v['bytes']} sha256={v['sha256']}")
    inventory.append(f"APP_SUMMARY files=119 bytes={sum(v['bytes'] for v in rows.values())}")
    good=data.replace(b'APP_SUMMARY files=0 bytes=0','\r\n'.join(inventory).encode())
    good=good.replace(b'PARTIAL',b'OK').replace(b'1601',b'2026').replace(b'utc=implausible',b'utc=unverified')
    report=review(good)
    assert report['stock']['match_119'] and not report['flags'] and report['installation']=='HOLD'
    private=good.replace(b'APP_SUMMARY',b'CREDENTIAL_NAME '+b'private_example.pem\r\nAPP_SUMMARY')
    censored=review(private)
    assert 'private_example' not in json.dumps(censored) and 'credential_names_present' in censored['flags']
    back=good.replace(b'second=39 ',b'second=20 ')
    assert 'utc_backwards' in review(back)['flags']
    rollover=good.replace(b'CLOCK tick=158007',b'CLOCK tick=4294967290').replace(b'CLOCK tick=159470',b'CLOCK tick=1457')
    assert review(rollover)['elapsed_ms']==1463
    for state in ('present','unknown'):
        failed=b'\r\n'.join(data.splitlines()[:2])+b'\r\nFAIL install.a_'+state.encode()+b' tick=9\r\n'
        assert review(failed)['status']=='STOP' and review(failed)['marker']==state
    assert 'qpc_unstable' in review(good.replace(b'TIMER ',b'TIMER unstable '))['flags']
    for invalid in (good[:-5],good+good,good.replace(b'install.a_absent',b'install.a_present'),
                    good.replace(b'CLOCK tick=',b'CLOCK tick=1 tick='),good.replace(b'\r\n',b'\n'),
                    good+b'\0',b'A'*1048577):
        try:review(invalid)
        except (AssertionError,ValueError):pass
        else:raise AssertionError('bad log accepted')
    print('Gate 0 partial, synthetic stock, redaction, clock reversal, rollover and 7 rejects OK')


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    test_review()
