"""Replay split music/guide receiver signals in the ARM settings reader, offline."""
import json
from unittest.mock import patch

from check_a011_bt import Return,run,checked,candidate
from test_ce_audio_preemption import AudioPreemption

FLAGS={'OASIS.61.Service':1,'OASIS.61.SW':2,'OASIS.61.DSP':4,
       'OASIS.77.Monitor':8,'OASIS.77.Wave':16,'OASIS.96.MusicBT':32,
       'OASIS.96.MusicUSB':64,'OASIS.96.MusicBT.GuideUSB':128}


def suite(*args):
    send=Return.send_video
    sessions=[]

    def capture(g,index):
        if index==0:
            sessions.append((g,[]))
        owner,observed=sessions[-1]
        assert owner is g and len(observed)==index
        bits=sum(FLAGS[g.names[h-0x6200]] for h,v in g.signals189.items() if v)
        assert all(0<=h-0x6200<len(g.names) for h in g.signals189)
        assert bits&~18==137 and bool(bits&16)==g.wave_opened
        assert len(g.wave_slots)==16*g.wave_opened
        observed.append(bits)
        send(g,index)

    with patch.object(Return,'send_video',capture):
        rows=checked(run,*args)
    for row,(g,observed) in zip(rows,sessions,strict=True):
        assert len(observed)==12 and not g.signals189
        assert all(x&2 for x in observed[1:])
        assert [i for i,x in enumerate(observed) if x&16]==(
            [0,1,9] if row['next_guide'] and not row['error'] else [0,1])
        row['status_bits']=observed+[0]
        AudioPreemption().run_arm('ce_a011_lease.c','-DA011_SAMPLES='+','.join(map(str,row['status_bits'])))
    return dict(bits=FLAGS,paths=rows,physical=False,speaker_verified=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(candidate(suite)['session'],indent=2,allow_nan=False))
