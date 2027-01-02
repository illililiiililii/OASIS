"""Offline Gate 0 reference for the .061 R14 through R17 enhanced APP. No device operations."""
import json
from hashlib import sha256
from pathlib import Path

from gates45_check import baseline, unique

DELTA = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/oasis92/r14-delta.json'
PIN = 'bddf0fd65eebdcc3f7d93eac6ce69a3d0d3643a7f6928300986b81f309b8836b'
INSTALLED = 'bab574fbe6442f320218eec7d5da3c233fec12b114bbd4af4f6a746ecf5f7267'


def enhanced():
    stock = baseline()['stock_app']
    raw = DELTA.read_bytes().replace(b'\r\n', b'\n')
    if sha256(raw).hexdigest() != PIN:
        raise ValueError('wrong R14 delta')
    changes = json.loads(raw, object_pairs_hook=unique)
    profile = stock | changes
    hashes = {k: v['sha256'] for k, v in profile.items()}
    image = json.dumps(hashes, sort_keys=True, indent=2).encode()
    if (len(profile) != 125 or len(changes) != 18 or
            sum(profile[k] == v for k, v in stock.items()) != 107 or
            sha256(image).hexdigest() != INSTALLED):
        raise ValueError('R14 installed inventory mismatch')
    return profile


def side93():
    """R15 AV side resource. The stock RB hash alone cannot identify a rollback."""
    stock = baseline()['stock_app']
    profile = enhanced()
    rb = '/application/av/rbmedia_lit.gcf'
    side = '/application/navi/oasisav.gcf'
    if side in profile or profile[rb] == stock[rb]:
        raise ValueError('unexpected R14 layout')
    profile[rb] = stock[rb]
    for name, size, pin in (
        (side, 17150657, '8d91bfeea3ca4787756926b348cfcfe7528efbb194b483b3740873a067a2bf6c'),
        ('/application/av/gddmedia.exe', 635904, 'b4cc1a8fc9c591b01e991be7e1a46009061ab08d2da90e8ef36f597cffcc647e'),
        ('/application/navi/nfdnavigui_lit.gcf', 28139349, 'b387fe745259089adbce5580c93104cd87c5a8c26f24f0ee1d58c74c31dd8d01')
    ):
        profile[name] = dict(bytes=size, sha256=pin)
    image = json.dumps({k:v['sha256'] for k,v in profile.items()}, sort_keys=True, indent=2).encode()
    if (len(profile)!=126 or sum(profile[k]==v for k,v in stock.items())!=108 or
            sha256(image).hexdigest()!='3fe8c46c05861ee0ca81a2a36a5e7b4b2b751d5da56505f19752c90856b650be'):
        raise ValueError('R15 inventory mismatch')
    return profile


def side94():
    """Only the pinned byte inventory for the PC candidate, never a release flag."""
    profile=side93()
    path='/application/navi/gddnavi.exe'
    if profile[path]['bytes']!=6205952:
        raise ValueError('unexpected R15 navigation')
    profile[path]=dict(bytes=6207488,sha256='47ce7fdb31bf6702c3d96a9f7901e7690fca57196c2289ca17c5a6e21237e806')
    image=json.dumps({k:v['sha256'] for k,v in profile.items()},sort_keys=True,indent=2).encode()
    if len(profile)!=126 or sha256(image).hexdigest()!='20d40de355cd654001c604553964e4caf133dd106aaf6897411e210b462ab637':
        raise ValueError('R16 inventory mismatch')
    return profile


def side95():
    """R17 and R16 have equal file lengths but a different settings implementation."""
    profile=side94()
    profile['/application/navi/gddnavi.exe']=dict(bytes=6207488,
        sha256='a21a3ff6f76e7b5d2e1743403c0480ed8c6434a6cf53ea6e50c62ca9c8d0594f')
    image=json.dumps({k:v['sha256'] for k,v in profile.items()},sort_keys=True,indent=2).encode()
    if len(profile)!=126 or sha256(image).hexdigest()!='ba4d7d8f63d5cd555234ea90dc794e184f9422adf6a0f4c6d7175e2311589b67':
        raise ValueError('R17 inventory mismatch')
    return profile


def interruption(raw, *, edition='a011-r15-enhanced'):
    """Diagnose a completed Gate scan of a mixed volume, never authorize retry.

    Do not export unrecognized filenames, hashes or log text. Only the exact
    manager body is evidence of byte identity, never proof it still starts.
    """
    from gates47_results import inventory,compare_bytes,MANAGER,RB
    if not __debug__:
        raise RuntimeError('require checked local analysis')
    report = compare_bytes(raw)
    lines = raw.decode('ascii').splitlines()
    if (report['status']!='OK' or report['credential_name_count']
            or sum(s.startswith('install.a_') for s in lines)!=1
            or any(s.startswith(('UNREAD ','FAIL ','END ','REG_LIMIT','CREDENTIAL_NAME'))
                   for s in lines[:-1])):
        raise ValueError('no complete APP scan')
    start, = [i for i,s in enumerate(lines) if s.startswith('BEFORE_APP_SCAN ')]
    end, = [i for i,s in enumerate(lines) if s.startswith('APP_SUMMARY ')]
    actual = inventory(lines)
    if end-start!=1+len(actual) or not all(s.startswith('APP ') for s in lines[start+1:end]):
        raise ValueError('unbound APP data')
    stock = baseline()['stock_app']
    if edition not in ('a011-r15-enhanced','a011-r16-enhanced','a011-r17-enhanced'):
        raise ValueError('unknown side-resource candidate')
    tag=edition.split('-')[1]
    target = {'r15':side93,'r16':side94,'r17':side95}[tag]()
    side = '/application/navi/oasisav.gcf'
    added = target.keys()-stock.keys()
    edits = {p for p in stock if stock[p]!=target[p]}
    assert len(added)==7 and len(edits)==11 and side in added and MANAGER in edits

    def state(p):
        if p not in actual:
            return 'absent'
        if actual[p]==stock.get(p):
            return 'stock'
        return tag if actual[p]==target[p] else 'unrecognized'

    # The normal manager renames the old executable during replacement.
    # In the R15 journal .up shares the old data chain, not a second copy.
    # The inventory can identify contents, never physical independence.
    backup = actual.get('/application/ucomh_new.up')
    backup_body = ('absent' if backup is None else
                   'stock' if backup == stock[MANAGER] else
                   tag if backup == target[MANAGER] else 'unrecognized')
    manager = state(MANAGER)
    values = [state(p) for p in edits]
    other = stock.keys()-edits
    return dict(manager=manager, rb=state(RB), side=state(side),
                manager_backup_body=backup_body, independent_recovery_proven=False,
                stock_edits=values.count('stock'), **{tag+'_edits':values.count(tag)},
                missing_edits=values.count('absent'), unknown_edits=values.count('unrecognized'),
                retained_differences=sum(state(p)!='stock' for p in other),
                additions=sum(state(p)==tag for p in added),
                unknown_additions=sum(state(p)=='unrecognized' for p in added),
                extra_count=len(actual.keys()-target.keys()), bootable=None, safe_to_retry=False,
                activation='HOLD', manager_body_known=manager in ('stock',tag))
