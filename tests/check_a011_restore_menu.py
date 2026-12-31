"""Read only the menu transition from the three returned APP boots."""
from hashlib import sha256
import sys
import json
from PIL import Image,ImageChops
from check_a011_cycle import HOME,lab
from check_a011_readback import DOC
from check_a011_lineage import read_receipt


def sequence(data):
    items={'set':b'CMAP::SendSetVolume() SEND - DeviceID:0xD0, FnCode:0xC1 (Vol=9)',
           'menu':b'CShotMngr::CreateShot(24)',
           'received':b'ImmediateMsgProc devID (0xd0) FCode 0xd1, lpData[0] 0x9',
           'processed':b'OnMsgReproc devID 0xd0, protocol->bFuncCode 0xd1'}
    if data.count(b'CMAP::SendGetVolume()')!=2 or any(data.count(k)!=1 for k in items.values()):
        raise ValueError('unexpected volume or menu evidence')
    return sorted(items,key=lambda name:data.index(items[name]))


def run(*,r13=False,repeat=False):
    if not __debug__:raise ValueError('checks required')
    prior=json.loads((DOC/'oasis46/restore.json').read_bytes())['phases']['cold']
    assert prior['menu'] and prior['stock_matches']==119 and not prior['usb']
    screens=[]
    cases=[]
    versions=('A011-R1','A011-R6','A011-R12')
    if repeat and not r13:raise ValueError('R13 comparison required')
    names=versions+('A011-R13',) if r13 else versions
    for i,version in enumerate(names+('A011-R13',) if repeat else names):
        cycle='cycle2' if i==len(names) else 'cycle1'
        root=HOME/(version+'-enhanced-'+cycle)
        record,pin=read_receipt(root,'restore-cold','enhanced',version)
        if cycle=='cycle2':
            from check_a011_lineage import SECOND_RETURN,R13_RETURN
            assert pin==SECOND_RETURN and record['first_return']['receipt']==cases[3]['receipt']==R13_RETURN
        row=record['restore-cold']
        assert row['cold_menu'] and row['app_count']==119 and not row['overlay_sectors'][0]
        assert not row['raw']['differing'] and row['settings_count']==18
        folder=root/'restore-cold'
        def read(name):
            p=folder/name
            assert p.resolve(strict=True)==p
            with lab.read_share(p):return p.read_bytes()
        assert sha256(read('writes.bin')).hexdigest()==row['pin']
        raw=read('oem.serial.log')
        report=json.loads(read('report.json'))
        assert report['stock_menu']['menu_rendered'] and report['usb_storage'] is None
        commands=report['recent_micom_requests']
        assert commands.count('d0 01 c2')==2 and commands.count('d0 03 c1 09 01')==1
        sig=[raw.count(k.encode('ascii')) for k in prior['observed_emulator_signatures']]
        assert sig==[1,1,1]
        png=read('oem.png')
        from io import BytesIO
        with Image.open(BytesIO(png)) as image:
            assert image.size==(800,480)
            screens.append(image.convert('RGB'))
        cases.append(dict(version=version,receipt=pin,serial=sha256(raw).hexdigest(),
                          order=sequence(raw),screen=sha256(png).hexdigest(),legacy_signatures=sig))
    assert cases[0]['screen']==cases[1]['screen']!=cases[2]['screen']==prior['screen']
    if r13:
        old=json.loads((DOC/'oasis91/a011-r12-restore-menu.json').read_bytes())
        assert old['cases']==cases[:3]
        if repeat:
            saved=json.loads((DOC/'oasis91/a011-r13-restore-menu.json').read_bytes())
            assert saved['current']==cases[3] and not saved['physical']
            diff=ImageChops.difference(screens[3],screens[4])
            return dict(physical=False,release=False,cycle=2,reference=cases[3],current=cases[4],
                        exact_46_match=cases[4]['screen']==prior['screen'],
                        pixels=sum(c!=(0,0,0) for c in diff.get_flattened_data()),box=diff.getbbox(),
                        actual_volume_confirmed=False)
        diff=ImageChops.difference(screens[2],screens[3])
        equal=cases[3]['screen']==prior['screen']
        if equal:assert diff.getbbox() is None
        return dict(physical=False,release=False,reference=cases[2],current=cases[3],
                    exact_r6_match=cases[3]['screen']==cases[1]['screen'],exact_46_match=equal,
                    pixels=sum(rgb!=(0,0,0) for rgb in diff.get_flattened_data()),box=diff.getbbox(),
                    actual_volume_confirmed=False)
    diff=ImageChops.difference(screens[1],screens[2])
    return dict(physical=False,release=False,cases=cases,exact_r6_match=False,exact_46_match=True,
                pixels=sum(rgb!=(0,0,0) for rgb in diff.get_flattened_data()),box=diff.getbbox())


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--r13'],['--r13','cycle2']):raise ValueError('fixed PC menus only')
    print(json.dumps(run(r13=bool(sys.argv[1:]),repeat=len(sys.argv)==3),indent=2))
