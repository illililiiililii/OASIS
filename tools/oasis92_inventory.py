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
