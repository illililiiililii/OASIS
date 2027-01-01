"""Offline Gate 0 reference for the .061 R14 enhanced APP. No device operations."""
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
