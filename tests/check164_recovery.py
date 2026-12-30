"""Bounded WaveOut refusal on the same synthetic receiver, no change to the 99-fault gate."""
import json
from check140_depth import AudioPreemption, DOC, one
from check163_persist import run as persistent


def run():
    if not __debug__:
        raise ValueError('checks required')
    fault, = json.loads((DOC/'guidance154-pressure.json').read_bytes())['incomplete']
    arm = AudioPreemption()
    rows = []
    for n in (20,21,22):
        first = one(arm,10,48,'REJECT94',n,video='finite164',
                    boundary=True,long=True,slice154=True)
        elapsed,wait,left,loss,closed,video,second,session = first.pop('second_fault')
        assert first == dict(fault,amount=n,unspent=n-5)
        assert not left and video==5 and elapsed==wait+16 and wait==min(n-5,16)*16
        assert closed==loss==1+(n==22) and second==(n<22) and session==38+(n==22)
        rows.append(dict(refusals=n,first_ack=5,first_completed=False,second_ack=second,
                         second_busy_ms=wait,second_elapsed_ms=elapsed,submitted_session=session,
                         video_ack=video,losses=loss,unspent=left))
    assert persistent()==json.loads((DOC/'guidance163-persist.json').read_bytes())
    return dict(physical=False,synthetic=True,decoder='stub',persistent_unchanged=True,cases=rows)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
