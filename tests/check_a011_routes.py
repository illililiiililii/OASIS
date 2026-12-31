"""Run six negative checks on copies of the pinned A011-R1 APP payloads."""
from check_a011_readback import (
    NAV, PREFIX, app_files, folder, hashes, read, record, verify_route,
)


def modules(profile):
    item=record(profile)
    pair=read(folder(profile)/'USB/GD13MY',tuple(item['archive']))
    inventory=hashes(pair)
    assert all(inventory[k]==v for k,v in item['files'].items())
    data={k.casefold():v for k,v in app_files(*pair)}
    return data[PREFIX+'i30usb.dll'],data[NAV]


def key(text):
    return (text+'\0').encode('utf-16le')


def drop(blob,text):
    token=key(text)
    assert token in blob
    return blob.replace(token,bytes(len(token)))


def main():
    if not __debug__:raise RuntimeError('enabled checks required')
    receiver,nav=modules('enhanced')
    shared,base=modules('base')
    assert shared==receiver
    verify_route('enhanced',receiver,nav)
    verify_route('base',shared,base)
    cases=[
        ('enhanced',receiver,base),
        ('base',shared,nav),
        ('enhanced',drop(receiver,'OASIS.96.MusicBT.GuideUSB'),nav),
        ('enhanced',receiver,drop(nav,'AA 점유 중')),
        ('enhanced',receiver,drop(nav,'Chime66')),
        ('base',shared+key('OASIS.61.DSP'),base),
    ]
    for case in cases:
        try:
            verify_route(*case)
        except AssertionError:
            continue
        raise AssertionError('route mismatch not detected')
    print('A011-R1 matched, rejected',len(cases),'in-memory substitutions')


if __name__=='__main__':
    main()
