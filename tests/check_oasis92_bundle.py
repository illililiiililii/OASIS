"""Reopen only the fixed PC archive. Nothing is installed or written."""
from configparser import ConfigParser
import json
from pathlib import Path
import sys

from check_a011_pair import (R14, read, OFFICIAL, OWNED, app_files, hashes, sizes, budget,
                             selection, verify_handoff, PREFIX, digest)
from check_a011_readback import record, verify_route, NAV
from check_a011_r14 import DRIVER, PIN
from oasis92_inventory import enhanced

ROOT = Path('D:/GD13MY-Dev-Interim/OASIS92_FIELD_PC-HOLD')
ROLES = {'enhanced':'01_개선형_R14', 'base':'02_기본형_PC보관', 'rollback':'03_개선형대응_순정복원'}


def kit(role, pins, archives):
    folder = ROOT / ROLES[role]
    assert folder.resolve(strict=True) == folder
    for name, pin in zip(('manifest.json','installed.json'), pins, strict=True):
        assert digest(folder/name) == pin
    media = folder/'USB'
    meta = json.loads((folder/'manifest.json').read_bytes())['files']
    files = [p for p in media.rglob('*') if p.is_file()]
    assert len(files) == len(meta) == 44
    assert {f.relative_to(media).as_posix().lower() for f in files} == set(meta)
    for f in files:
        expected = meta[f.relative_to(media).as_posix().lower()]
        assert f.resolve(strict=True) == f and f.stat().st_size == expected['bytes']
        assert digest(f) == expected['sha256']
    model = media/'GD13MY'
    ini = ConfigParser(interpolation=None)
    ini.read_string((model/'install.ini').read_text('utf8'))
    for section in ('app','bsp','acc','map','micom','bluetooth'):
        assert ini.getint(section,'install') == int(section=='app')
    assert not any(ini.getint(k,'format') for k in ('app','acc','map'))
    assert not any(ini.getint('option',k) for k in ('partitioning','reset mode','new ui'))
    assert ini.has_section('del') == (role=='rollback')
    if role=='rollback':
        assert ini.getint('del','install') == 1 and ini.getint('del','filecount') == 6
        assert len(ini['del']) == 8
        assert {ini['del'][f'file{k:02d}'].replace('\\','/').lower() for k in range(1,7)} == {
            '/diska'+name for name in OWNED}
    return read(model,tuple(archives)),json.loads((folder/'installed.json').read_bytes())


def audit():
    if not __debug__ or sys.argv[1:] or ROOT.resolve(strict=True) != ROOT:
        raise ValueError('fixed local archive only')
    original = read(ROOT/'04_순정APP119_예비/APP', OFFICIAL)
    stock = hashes(original)
    assert len(stock) == 119
    info = record('enhanced',R14)
    _,_,_,archives,_ = selection(True)
    restore, restored = kit('rollback',info['rollback_pins'],archives[1])
    assert restored == stock
    result = dict(installation='HOLD',physical=False,revision=R14)
    for profile in ('enhanced','base'):
        item = record(profile,R14)
        pair, final = kit(profile,item['pins'],item['archive'])
        files = {name.casefold():blob for name,blob in app_files(*pair)}
        updates = hashes(pair)
        assert len(final)==125 and final == stock | updates and final.keys()-stock.keys()==OWNED
        assert final[DRIVER] == PIN and len(files[DRIVER]) == 254976
        verify_handoff(files[PREFIX+'i30nav.dll'],R14)
        verify_route(profile,files[DRIVER],files[NAV])
        assert budget(sizes(original), sizes(pair)) == item['stages']['install']
        result[profile] = dict(app=len(final), updates=len(files), receiver_sha256=PIN,
                               virtual_install_margin_clusters=item['stages']['install']['margin'])
        if profile == 'enhanced':
            assert hashes(restore) == {p:stock[p] for p in updates if p in stock}
            assert {p:v for p,v in (final | hashes(restore)).items() if p not in OWNED} == stock
            manifest = enhanced()
            assert all(manifest[k] == dict(bytes=len(v),sha256=updates[k]) for k,v in files.items())
            result['rollback'] = dict(restored=len(stock),replaced=len(hashes(restore)),removed=len(OWNED))
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
