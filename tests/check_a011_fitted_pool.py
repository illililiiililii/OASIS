"""Capture fitted cluster pools for four R13 virtual menu transitions. No disk writes."""
from check_a011_cursor_order import inventory,trial,basis,sizes,runs,LIMIT,GAP,TARGET,return_inputs
from check_a011_paired_order import ranges
from check_a011_cursor import audit_start,read_receipt,ORDER,state
from check_a011_lineage import R13,SECOND_RETURN,verify_origin
import json
import sys


def capture():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed R13 journals only')
    mat,order,undo,pins=inventory()
    root,js,proof,_=audit_start('enhanced',R13,'cycle2')
    last,pin=read_receipt(root,'restore-cold','enhanced',R13)
    assert pin==SECOND_RETURN
    verify_origin(last,proof)
    js.extend((root/k/'writes.bin',last[k]['pin']) for k in ORDER[:-1])
    mat.append(state(js,last['restore-applied']))
    stock,installed,restored=[m[0] for m in mat[:3]]
    up=sizes(installed,order)
    down=sizes(restored,undo)
    assert sizes(stock,undo)==down and up[TARGET]==down[TARGET]==152767
    fixed=mat[1][1].difference(*(installed[p] for p in order))
    original=basis(mat[0],order,322420,set(),False)
    models=[]
    current=None
    for i,(files,used) in enumerate(mat[1:]):
        paths=undo if i%2 else order
        high={k for k in used if k>=LIMIT}
        assert used.difference(*(files[p] for p in paths))==fixed
        area=ranges((set(range(2,LIMIT))|high)-fixed-set(GAP)-{1509}) if i else None
        ref={p:runs(files[p]) for p in paths}
        args=return_inputs(area,current,undo) if i else original
        current=trial(*args,down if i%2 else up,paths)
        assert current==ref
        models.append(dict(pool=area,observed=ref))
    return dict(physical=False,release=False,version=R13,receipts=dict(**pins,second=pin),
                assumption='fixed gaps and upper regions fitted to four archived transitions',
                order=order,undo=undo,up=up,down=down,existing=sizes(stock,stock),
                original=original,models=models)


if __name__=='__main__':print(json.dumps(capture(),indent=2))
