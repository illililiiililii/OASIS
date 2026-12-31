"""Prepare a fixed R13 evidence subset for role 09. Never write to the package or approve it."""
from hashlib import sha256
import io
import json
import sys
from PIL import Image

from check96_acquisition import DOC,ROOT
from check_a011_hold_kits import R13,BUILD
from check_a011_hold_inventory import described,summary
from check_a011_wim import _regular,_local

NAMES=('inventory','enhanced-install','install-completion','restore-menu','restore-completion',
       'restore-sectors','user-install','user-restore','early-space','cycle2-menu-rejected',
       'cycle2-install-completion','cycle2-user-install','cycle2-restore-menu','cycle2-restore-early',
       'cycle2-restore-sectors','cycle2-restore-summary','cycle2-user-restore','camera','undo-camera',
       'repeat-undo-camera','repeat-rear-set','earlier-stock','earlier-enhanced','2226-clock',
       'aa-rear2227-rejected','switch-auth','signal','usb-return')


def check(reports):
    if set(reports)!=set(NAMES):raise ValueError('missing or unrelated evidence')
    for item in reports.values():
        if (item.get('physical',False) is not False or item.get('release',False) is not False or
                item.get('version',R13)!=R13):
            raise ValueError('wrong trial scope')
    first=reports['restore-completion']['cold_receipt']
    second=reports['cycle2-restore-summary']['normal_menu']
    assert second['first_return']['receipt']==first and second['cycle']==2
    assert second['history']['restore-cold']['app_count']==119
    assert second['history']['restore-cold']['changed_from_user_snapshot']==['/drfish/ergpsres.log']
    assert reports['cycle2-menu-rejected']['accepted'] is False
    assert reports['cycle2-restore-sectors']['cold_verified'] is False
    assert reports['cycle2-restore-sectors']['phase']=='restore-applied'
    assert reports['restore-sectors']['same_file_bytes'] and reports['restore-sectors']['stock_members']==119
    receipts=[]
    for prefix in ('','cycle2-'):
        for side in ('install','restore'):
            user=reports[prefix+'user-'+side]
            assert user['side']==side and user['profile_retained'] and user['map_files']==914
            assert user['map_partition_sha256']==reports['user-install']['map_partition_sha256']
            if prefix and side=='restore':
                expected=second['receipt']
            else:
                end=reports[prefix+side+'-completion']
                assert end['members']==(125 if side=='install' else 119)
                assert end['virtual_completion'] and not end['physical_power_cut_verified']
                expected=end['cold_receipt']
            assert user['receipt']==expected and expected not in receipts
            receipts.append(expected)
    assert [x['events']['full'] for x in reports['repeat-rear-set']['cases']]==[81278,126108,210266]
    assert reports['earlier-enhanced']['partial']==[[4,'dma'],[4,'w1c']]
    assert reports['2226-clock']['prior_rejected'] and reports['2226-clock']['goodbye']
    failure=reports['aa-rear2227-rejected']
    assert failure['passed'] is False and failure['foreground']['missing_pixels']==23223
    assert not reports['signal']['speaker_verified'] and not reports['usb-return']['hardware_adapter_verified']
    return receipts


def read(path):
    _local(path.parent)
    info=_regular(path)
    if not 0<info.st_size<4*1024**2:raise ValueError('unexpected evidence size')
    data=path.read_bytes()
    if len(data)!=info.st_size or info.st_mtime_ns!=_regular(path).st_mtime_ns:
        raise ValueError('evidence changed')
    return data


def prepare():
    if not __debug__:raise ValueError('checked HOLD evidence only')
    result={}
    reports={}
    for name in NAMES:
        path=DOC/('a011-r13-'+name+'.json')
        data=read(path).replace(b'\r\n',b'\n')
        reports[name]=json.loads(data)
        result['evidence/'+path.name]=data
    receipts=check(reports)
    for name in ('camera','undo-camera','repeat-undo-camera','earlier-stock','earlier-enhanced'):
        observation=reports[name]['observation']
        key=observation['key']
        if not key.isascii() or not key.isalnum():raise ValueError('invalid capture key')
        path=ROOT/('rear96'+key)/('compare89sync'+key)/'camera.png'
        data=read(path)
        assert sha256(data).hexdigest()==observation['screens']['camera']
        with Image.open(io.BytesIO(data)) as img:
            assert img.format=='PNG' and img.size==(800,480)
            img.verify()
        result['settled-only/'+key+'.png']=data
    return result,receipts


def review():
    result,receipts=prepare()
    files={name:list(described(data)) for name,data in result.items()}
    return dict(version=R13,physical=False,release=False,complete=False,build_record=BUILD,
                scope='role 09 subset only, settled PNGs do not show first fields',
                cold_receipts=receipts,manifest_sha256=sha256(summary(files)).hexdigest(),
                files=files)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('no alternative inputs')
    print(json.dumps(review(),indent=2,allow_nan=False))
