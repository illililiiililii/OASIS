"""Verify the installed R13 lab composition before any virtual CE run."""
import json
import sys
from hashlib import sha256

from check_a011_r13_layout import layout,emu,reference
from check_a011_mix_signal import paths
from check_a011_source import installed_r13
from oasis50_audio import AudioMonitor


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('closed R13 only')
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(f for f,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    report={}
    def exercise(dll,*args):
        raw=dll.read_bytes()
        report['layout']=layout(raw)
        for config in ({},{'drained_trial':True},{'full_mix_trial':True}):
            try:AudioMonitor(raw,**config)
            except ValueError:pass
            else:raise AssertionError('foreign observer accepted R13')
        report['cases']=paths(frames,dll,*args,r13=True)
        report['submission']=paths(frames,dll,*args,r13=True,observe=True)
    from contextlib import redirect_stdout
    with redirect_stdout(sys.stderr),installed_r13('Route205Packet',exercise=exercise) as (_,_,raw):
        assert layout(raw)==report['layout']
        assert report['submission']['call']==report['layout']['wave']
    return dict(version='A011-R13',physical=False,installed=False,synthetic=True,
                speaker_verified=False,**report)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
