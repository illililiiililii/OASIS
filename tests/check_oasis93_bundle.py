"""Verify roles in the actual HOLD kit, independently of the final index."""
from configparser import ConfigParser
from pathlib import Path
import json

from check_a011_readback import record,verify_route,verify_handoff,NAV,PREFIX
from check_a011_r14 import DRIVER,PIN
from check_oasis93_side import OWNED,OWN,TARGET,app_files
from check_oasis93_stage import R14,receipt,PINS,read,OFFICIAL,hashes
from oasis92_inventory import baseline,side93
from oasis92_verify import info,digest,inventory
from oasis_a011_device_contract import runtime_contract

ROOT=Path('D:/GD13MY-Dev-Interim/OASIS93_FIELD_PC-HOLD')
FOLDERS=('01_개선형_R15','02_기본형_PC보관','03_개선형대응_순정복원')
STEMS={'gd13my/app.hdr','gd13my/app.spd.000','gd13my/install.crc','gd13my/install.ini','i30_2013.ver'}


def settings(text,rollback):
    ini=ConfigParser(interpolation=None)
    ini.read_string(text)
    for section in ('app','bsp','acc','map','micom','bluetooth'):
        assert ini.getint(section,'install')==int(section=='app')
    assert not any(ini.getint(s,'format') for s in ('map','app','acc'))
    assert not any(ini.getint('option',k) for k in ('partitioning','reset mode','new ui'))
    assert ini.has_section('del')==rollback
    if rollback:
        assert ini.getint('del','install')==1 and ini.getint('del','filecount')==7
        assert len(ini['del'])==9
        remove={ini['del'][f'file{k:02d}'].replace(chr(92),'/').casefold() for k in range(1,8)}
        assert remove=={'/diska'+k for k in OWN}


def media(root_dir,folder,pins,archives,rollback=False):
    root=root_dir/folder
    assert {p.name for p in root.iterdir()}=={'manifest.json','installed.json','USB'}
    for name,pin in zip(('manifest','installed'),pins,strict=True):
        assert digest(root/(name+'.json'))==pin
    expected=json.loads((root/'manifest.json').read_bytes())['files']
    files=list(inventory(root/'USB'))
    assert len(files)==len(expected)==44
    actual={}
    for p in files:
        name=p.relative_to(root/'USB').as_posix().casefold()
        assert name not in actual
        actual[name]={'bytes':info(p).st_size,'sha256':digest(p)}
        assert actual[name]==expected[name]
    assert actual==expected
    model=root/'USB/GD13MY'
    settings((model/'install.ini').read_text('utf8'),rollback)
    return actual,read(model,tuple(archives)),json.loads((root/'installed.json').read_bytes())


def tickets(root_dir,folder):
    root=root_dir/folder
    expected=(root/'SHA256SUMS.txt').read_text('utf8').splitlines()
    actual={p.relative_to(root).as_posix():digest(p) for p in inventory(root) if p.name!='SHA256SUMS.txt'}
    assert len(expected)==len(actual)
    assert actual=={name:pin for pin,name in (s.split('  ',1) for s in expected)}
    return len(actual)


def verify(*, r16=False, r17=False):
    if r16 and r17:raise ValueError('one candidate only')
    root_dir,folders,release,pairs,inventory_check=ROOT,FOLDERS,receipt(),PINS,side93
    if r17:
        from check_oasis95_stage import receipt as new_receipt, PINS as new_pairs
        from oasis92_inventory import side95
        root_dir=ROOT.with_name('OASIS95_FIELD_PC-HOLD')
        folders=('01_개선형_R17',*FOLDERS[1:])
        release,pairs,inventory_check=new_receipt(),new_pairs,side95
    elif r16:
        from check_oasis94_stage import receipt as new_receipt, PINS as new_pairs
        from oasis92_inventory import side94
        root_dir=ROOT.with_name('OASIS94_FIELD_PC-HOLD')
        folders=('01_개선형_R16',*FOLDERS[1:])
        release,pairs,inventory_check=new_receipt(),new_pairs,side94
    if not __debug__ or root_dir.resolve(strict=True)!=root_dir or not (root_dir/'HOLD.txt').is_file():
        raise ValueError('fixed local PC archive required')
    stock_root=root_dir/'04_순정APP119_예비'
    stock=hashes(read(stock_root/'APP',OFFICIAL))
    assert len(stock)==119 and stock==json.loads((stock_root/'stock119.json').read_bytes())
    assert stock=={k:v['sha256'] for k,v in baseline()['stock_app'].items()}
    base=record('base',R14)
    result={'installation':'HOLD','physical':False,'release':False,'stock':len(stock)}
    restore,undo,restored=media(root_dir,folders[2],release['rollback_pins'],pairs[1],True)
    assert restored==stock
    for edition,name,pins,archives in (
            ('enhanced',folders[0],release['pins'],pairs[0]),
            ('base',folders[1],base['pins'],base['archive'])):
        actual,archive,installed=media(root_dir,name,pins,archives)
        assert actual.keys()==restore.keys() and {k for k in actual if actual[k]!=restore[k]}==STEMS
        files={k.casefold():v for k,v in app_files(*archive)}
        updates=hashes(archive)
        assert TARGET not in updates and installed==stock|updates
        assert installed.keys()-stock.keys()==(OWN if edition=='enhanced' else OWNED)
        assert installed[DRIVER]==PIN and len(files[DRIVER])==254976
        verify_handoff(files[PREFIX+'i30nav.dll'],R14)
        verify_route(edition,files[DRIVER],files[NAV])
        contract=runtime_contract(files,installed)
        assert contract['checked']==178 and not contract['identity_in_payload'] and not contract['field_eligible']
        result[edition]=dict(revision=release['version'] if edition=='enhanced' else R14,
            files=len(actual),manifest=pins[0],app=len(installed),receiver=PIN,imports=contract['checked'])
        if edition=='enhanced':
            assert installed=={k:v['sha256'] for k,v in inventory_check().items()}
            assert hashes(undo)=={k:stock[k] for k in updates if k in stock}
            assert {k:v for k,v in (installed|hashes(undo)).items() if k not in OWN}==stock
            result['rollback']=dict(files=len(restore),replaced=len(hashes(undo)),removed=len(OWN),
                                    manifest=release['rollback_pins'][0],restored=len(restored))
    result['gate_files']=tickets(root_dir,'05_Gate0_진단도구')
    result['benchmark_files']=tickets(root_dir,'06_실기성능시험')
    assert (result['gate_files'],result['benchmark_files'])==(3,7)
    source=Path(__file__).resolve().parents[1]
    code=root_dir/'07_PC분석/tools'
    names=[p.name for p in inventory(code)]
    assert len(names)==21
    for name in names:
        assert name.endswith('.py')
        assert (code/name).read_bytes().replace(b'\r\n',b'\n')==(source/'tools'/name).read_bytes().replace(b'\r\n',b'\n')
    result['offline_modules']=len(names)
    return result


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['--r16'],['--r17']):raise ValueError('fixed local kit only')
    print(json.dumps(verify(r16='--r16' in sys.argv,r17='--r17' in sys.argv),indent=2))
