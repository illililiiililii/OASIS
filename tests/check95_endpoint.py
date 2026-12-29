"""Time two read-only snapshots of the same existing A2DP sink. No mixer changes."""
import json
from statistics import median
from time import perf_counter_ns


def compare():
    import psutil
    from pycaw.pycaw import AudioUtilities
    from oasis92_sink import default_output,output_sessions
    if not __debug__:
        raise ValueError('checks required')
    def pid():
        return psutil.win_service_get('Audiosrv').pid()
    service=pid()
    assert service
    def old():
        return AudioUtilities.GetSpeakers(),AudioUtilities.GetAllSessions()
    def new():
        d=default_output()
        return d,output_sessions(d,service)
    def state(d):
        volume=d.EndpointVolume
        return d.id,volume.GetMute(),volume.GetMasterVolumeLevelScalar()
    def sample(f):
        start=perf_counter_ns()
        d,rows=f()
        device=state(d)
        selected=[s for s in rows if s.ProcessId==service and s.DisplayName.endswith(' A2DP SNK)')]
        if len(selected)!=1:
            raise ValueError('one existing Windows BT sink required')
        s,=selected
        value=(device,s.InstanceIdentifier,s.DisplayName,s.State,s.SimpleAudioVolume.GetMute(),
               s.SimpleAudioVolume.GetMasterVolume())
        if f is new:
            assert state(default_output())==device
        assert pid()==service
        return value,round((perf_counter_ns()-start)/1e6,3)
    expected,_=sample(old)
    assert expected[0][0] and expected[1]
    measured=[]
    for f in (old,new,new,old)*4:
        current,t=sample(f)
        if current!=expected:
            raise ValueError('audio output or receiver changed')
        measured.append((f.__name__,t))
    return dict(samples=measured,median_ms={k:round(median(t for name,t in measured if name==k),3)
                                           for k in ('old','new')},paired=True,mixer_writes=0)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
