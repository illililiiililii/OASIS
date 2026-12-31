"""Read-only screening for a first rollback without the measured trailing FAT walk."""
from collections import Counter
from hashlib import sha256
import json
import sys

from check_a011_cursor_order import inventory,search,R13
from check_a011_repeat_rear import DOC,suffix


def distribution(layouts,offset):
    bins=Counter()
    for layout,count in layouts.items():
        _,sectors=suffix(layout,offset)
        bins[len(sectors)]+=count
    return dict(logical=offset,minimum=min(bins),maximum=max(bins),no_tail=bins[0],
                pairs=sum(bins.values()),histogram=sorted(bins.items()))


def check():
    if not __debug__ or sys.argv[1:]:raise ValueError('only archived R13 inputs')
    data=(DOC/'a011-r13-repeat-rear-set.json').read_bytes().replace(b'\r\n',b'\n')
    trial=json.loads(data)
    cases=trial['cases']
    assert trial['physical'] is trial['release'] is False and trial['version']==R13 and len(cases)==3
    assert all(c['suffix_model']['exact_sequence'] for c in cases)
    offsets=sorted({c['suffix_model']['max_logical'] for c in cases})
    assert offsets==[119217,131558]
    original=json.loads((DOC/'a011-r13-first-cursor-order.json').read_bytes())
    mat,order,undo,pins=inventory()
    assert original['receipts']==pins
    layouts=Counter()
    def capture(chain):layouts[chain]+=1
    control=search(mat,order,undo,capture=capture)
    assert control==original['result'] and sum(layouts.values())==control['retained']
    return dict(version=R13,physical=False,release=False,modified=False,model_only=True,
                observations=sha256(data).hexdigest(),receipts=pins,baseline=control,
                distinct_layouts=len(layouts),largest_last_run=max(layout[-1][1] for layout in layouts),
                estimates=[distribution(layouts,x) for x in offsets])


if __name__=='__main__':print(json.dumps(check(),indent=2))
