"""Volatile R9 product build. Keep the R8 PC installation and USB unchanged."""
from hashlib import sha256
import json
import sys

from check188_worker import a011_receiver
from check_a011_pair import PREFIX,DISPLAY7,INPUT8,verify_handoff
from check_a011_readback import R8,record,REVISIONS,DOC


def inspect():
    if not __debug__:raise ValueError('full receiver checks required')
    prior=(DOC/'oasis91'/(R8+'.json')).read_bytes().replace(b'\r\n',b'\n')
    assert sha256(prior).hexdigest()==REVISIONS[R8]
    old=json.loads(prior)['receiver']
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True)
    assert set(modules)=={'i30nav.dll','i30usb.dll','i30aa.exe'}
    assert not any(checks[k] for k in ('release','physical','installed'))
    assert checks['identity']==old['identity']=='A010 public binding'
    for k in ('usb_cases','controls','sw','imports','route','sizes'):
        assert checks[k]==old[k],k
    assert checks['composition']==old['composition']|{'ce_aa_projection.c':
            'b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77'}
    verify_handoff(modules['i30nav.dll'],R8)
    hashes={k:sha256(raw).hexdigest() for k,raw in modules.items()}
    for profile in ('base','enhanced'):
        old_files=record(profile,R8)['files']
        assert old_files[PREFIX+'i30usb.dll']==INPUT8!=hashes['i30usb.dll']
        assert old_files[PREFIX+'i30nav.dll']==DISPLAY7==hashes['i30nav.dll']
        assert old_files[PREFIX+'i30aa.exe']==hashes['i30aa.exe']
    return dict(receiver=checks,hashes=hashes,physical=False,installed=False,release=False)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('fixed in-memory build only')
    print(json.dumps(inspect(),indent=2,allow_nan=False))
