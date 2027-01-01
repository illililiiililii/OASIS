"""Inspect both PC payloads against stock exports, Gate references and interrupted logical states."""
import json
from hashlib import sha256

from check_a011_readback import record,verify_route,verify_handoff,NAV,PREFIX
from check_a011_r14 import DRIVER,PIN
from check_oasis93_side import OWNED,OWN,SIDE,TARGET,sizes,app_files,budget
from check_oasis93_stage import (readback,UP,BACK,HOME,R14,folder,PINS,read,OEM,OFFICIAL,
                                 digest,hashes,verify_copy)
from oasis92_inventory import baseline,side93
from oasis86_recovery import fault_matrix
from oasis_a011_device_contract import runtime_contract


def verify():
    if not __debug__:
        raise ValueError('assertions required')
    stock,installed,meta = readback()
    factory = read(OEM/'GD13MY',OFFICIAL)
    original = baseline()['stock_app']
    assert stock == {k:v['sha256'] for k,v in original.items()}
    base = record('base',R14)
    base_dir = folder('base',R14)
    for p,pin in zip(('manifest','installed'),base['pins'],strict=True):
        assert digest(base_dir/(p+'.json')) == pin
    assert verify_copy(base_dir/'USB',json.loads((base_dir/'manifest.json').read_bytes())['files']) == 44
    report = {'release':False,'physical':False,'logical_interruptions_only':True}
    undo = read(BACK/'USB/GD13MY',PINS[1])
    for edition,root,pins in [('enhanced',UP,PINS[0]),('base',base_dir,tuple(base['archive']))]:
        pair = read(root/'USB/GD13MY',pins)
        files = {k.casefold():v for k,v in app_files(*pair)}
        final = stock|hashes(pair)
        remove = OWN if edition=='enhanced' else OWNED
        assert final.keys()-stock.keys() == remove and TARGET not in files
        assert final == json.loads((root/'installed.json').read_bytes())
        assert final[DRIVER]==PIN and len(files[DRIVER])==254976
        verify_handoff(files[PREFIX+'i30nav.dll'],R14)
        verify_route(edition,files[DRIVER],files[NAV])
        contract = runtime_contract(files,final)
        assert contract['checked']==178 and not contract['identity_in_payload']
        stages = {'install':budget(sizes(factory),sizes(pair))}
        result = dict(archive=pins,app=len(final),changes=len(files),contract=contract,stages=stages,
                      driver=PIN,source=meta['version'] if edition=='enhanced' else R14)
        if edition=='enhanced':
            assert final==installed
            change = {k:dict(bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in files.items()}
            full = original|change
            assert full==side93()
            back = {k.casefold():dict(bytes=len(v),sha256=sha256(v).hexdigest())
                    for k,v in app_files(*undo)}
            result['install_faults'] = fault_matrix(original,full,change,set())
            result['restore_faults'] = fault_matrix(full,original,back,remove)
            active = sizes(factory)|sizes(pair)
            retained = {k:n for k,n in active.items() if k not in remove}
            stages['restore'] = budget(retained,sizes(undo))
            stages['missing_release'] = budget(retained|{SIDE:active[SIDE]},sizes(undo))
            assert stages['install']['margin']>=4250 and stages['restore']['margin']>=4275
            assert stages['missing_release']['margin']==-29222
        else:
            assert stages['install']==base['stages']['install']
        report[edition]=result
    return report


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
