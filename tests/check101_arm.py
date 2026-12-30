"""Pinned AV99 reader specialized to the single AV101 direct pack. Isolated ARM only."""
from hashlib import sha256
import json
from pathlib import Path

from check99_atlas import Linked, PROBE, make, review
from check99_fit import occupied, margin
from check101_pack import LAB, DOC

SIZE = 2048739
PIN = 'ac3cdaa745f15097236b80afcd6c1583c696361c72d3882c66684e6402e84d8d'


def direct():
    if not __debug__ or LAB.resolve()!=LAB:
        raise ValueError('checked offline test required')
    source = Path(__file__).resolve().parents[1]/'src/ce/experiments/atlas98.h'
    header = source.read_text(encoding='utf8')
    old = json.loads((DOC/'rear99-linked.json').read_bytes())
    assert sha256(header.encode()).hexdigest() == old['header'] == (
        '324cca15406938482e2e588739cf9c89bf2cbe1d0fdbb75fdf3e584562494fa1')
    assert header.count('AV99_BYTES=2173163') == PROBE.count('#include "atlas98.h"') == 1
    tuned = header.replace('AV99_BYTES=2173163',f'AV99_BYTES={SIZE}')

    class Direct(Linked):
        probe = PROBE.replace('#include "atlas98.h"',tuned)

    data = (LAB/'av101-direct.pc').read_bytes()
    expected = json.loads((DOC/'rear101-pack.json').read_bytes())['profiles']['direct']
    assert len(data)==SIZE==expected['bytes'] and sha256(data).hexdigest()==PIN==expected['sha256']
    return Direct,tuned,data,old,expected


def run():
    Direct,tuned,data,old,expected = direct()
    result = review(*make(),data,PIN,SIZE,Direct)
    changed = {'pack','linked','extra_decoded_bytes','extra_calls','total_calls'}
    assert result.keys()==old.keys() and {k for k in result if result[k]!=old[k]}==changed
    assert result['extra_calls']==expected['linked']
    assert old['extra_decoded_bytes']>result['extra_decoded_bytes']
    assert old['total_calls']>result['total_calls']
    parts = occupied(Direct.probe)
    budget = margin(SIZE,sum(parts.values()),0)
    assert min(budget)>0 and budget==expected['budget']
    selected = json.loads((DOC/'rear101-select.json').read_bytes())
    assert not selected['accepted'] and selected['available_clusters']==4252
    spent = (SIZE+511)//512+(sum(parts.values())+511)//512
    assert spent==4006 and selected['available_clusters']-spent==246
    result.update(conditional_select_clusters=selected['available_clusters']-spent,
                  compiled_header=sha256(tuned.encode()).hexdigest(),
                  allocated_sections=parts,headroom_with_probe=budget)
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
