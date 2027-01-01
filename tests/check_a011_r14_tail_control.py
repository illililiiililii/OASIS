"""R14 second restore: move two equal-role extents in the temporary CE overlay only."""
import json
from hashlib import sha256
from check89_layout import BLOCKS, runs

KEY='MatchedR14RollbackTail26'
OLD='MatchedA011R14EnhancedUndoRepeat26'
PROFILE='a011r14-enhanced-repeat-undo'
SPEC={KEY:(PROFILE,'tail14','26','path')}
SOURCE=[(93953,73598),(168588,315),(168908,37934),(210133,8918),(219613,123),(221831,31879)]
ORDER=[SOURCE[k] for k in (0,1,5,3,4,2)]


def plan(original):
    if not __debug__ or len(original)!=BLOCKS or runs(original)!=SOURCE:
        raise ValueError('only actual six-run R14 second rollback')
    changed=[c for a,n in ORDER for c in range(a,a+n)]
    assert sorted(changed)==original and changed[0]==original[0]
    assert runs(changed)==ORDER and BLOCKS-ORDER[-1][1]<119217
    return changed


def validate(meta):
    from check96_acquisition import DOC, ROOT
    path=ROOT/('rear96'+OLD)/('compare89sync'+OLD)/'input89.json'
    row=json.loads((DOC/'a011-r14-repeat-undo-camera.json').read_bytes())['observation']
    assert path.resolve(strict=True)==path and sha256(path.read_bytes()).hexdigest()==row['context']
    old=json.loads(path.read_bytes())
    assert old['profile']==PROFILE and len(old['pins'])==13 and old['layout_proof'] is None
    assert old['files']==119 and old['mode']=='original' and old['runs']==list(map(list,SOURCE))
    change=meta['layout_proof']
    assert change['files']==119 and change['mode']=='tail14'
    assert change['before']==old['runs'] and change['after']==list(map(list,ORDER))
    assert change['ownership']==dict(owned=322419,bad=0,unowned=0)
    assert change['allocation']=='728fd1a600d198b797b7b6eb69c5bbf9c894199a1dbba42bfd56cb9086a00071'
    assert change['sha256']=='d16087e1a2ed3c09a6ba004b4ae4fc6209301044f02f40277944736eeba8e472'
    assert meta==dict(old,mode='tail14',runs=change['after'],layout_proof=change)


def audit():
    import sys
    from check96_matched import audit as measured
    from check_a011_rear_set import same_contact, delta, return_pixels
    from check_a011_repeat_rear import before_contact
    from check_a011_camera import milestones
    from check_a011_wait import DOC, ROOT, inspect
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed RAM control only')
    old=json.loads((DOC/'a011-r14-repeat-undo-camera.json').read_bytes())['observation']
    stock=json.loads((DOC/'rear96Matched96Stock26.json').read_bytes())
    new=measured(KEY)
    folder=ROOT/('rear96'+KEY)/('compare89sync'+KEY)
    frame_data=[json.loads(b) for b in (folder/'rear86.jsonl').read_bytes().splitlines()]
    partial=[(e['seq'],e['edge']) for e in frame_data
             if e['event']=='camera75' and 0<e['keys']<360777]
    rows=[]
    for row in (stock,old,new):
        same_contact(row,stock)
        assert row['files']==119 and row['dispatcher']==stock['dispatcher']
        m=inspect(row)
        rows.append(dict(milestones=milestones(row),mmc=m,tail=before_contact(row,m),
                         return_pixels=return_pixels(row)))
    assert old['key']==OLD and old['full']['tick']==209477
    assert rows[1]['tail']['observed']==252
    assert len(new['runs'])==len(old['runs'])==6 and new['runs'][0]==old['runs'][0]
    return dict(version='A011-R14',physical=False,release=False,installed=False,
                ram_only=True,hz=32768,observation=new,partial=partial,comparisons=rows,
                vs_stock=delta(rows[2]['mmc'],rows[0]['mmc']),
                vs_original=delta(rows[2]['mmc'],rows[1]['mmc']))


if __name__=='__main__':
    print(json.dumps(audit(),indent=2,allow_nan=False))
