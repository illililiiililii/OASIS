"""Continue the original 48 ms legacy pressure failure through all 99 refusals."""
import json

from check140_depth import AudioPreemption,DOC,one
from check164_recovery import run as bounded


def run():
    if not __debug__:raise ValueError('checks required')
    first,=json.loads((DOC/'guidance154-pressure.json').read_bytes())['incomplete']
    observed=one(AudioPreemption(),10,48,'REJECT94',99,video='exhaust011',
                 boundary=True,long=True,slice154=True)
    denied,session,grants,losses,releases,video,ack,writes=observed.pop('second_fault')
    assert observed==first and first['unspent']==94 and not first['full']
    assert [denied,session,grants,losses,releases,video,ack,writes]==[99,43,6,6,6,15,1,18]
    previous=bounded()
    assert previous['persistent_unchanged'] and len(previous['cases'])==3
    return dict(physical=False,synthetic=True,decoder='stub',legacy_headers=10,
                initial=first,denied=denied,rejected_acks=0,focus_grants=grants,
                losses=losses,lost_output_releases=releases,video_ack=video,
                accepted_session=session,accepted_acks=ack,blocks=writes,
                initial_complete=False,previous_boundaries=previous)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
