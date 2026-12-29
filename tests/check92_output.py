"""Read only Windows peak meters for one existing CE desktop and one A2DP sink.
Never record audio, device names, session identifiers or another app's session.
"""
import json
from pathlib import Path
import sys
from time import monotonic, sleep, time

from oasis92_sink import FLOOR


def signals(samples):
    counts=[0]*6
    for bt,ce,device in samples:
        if not all(0<=p<=1 for p in (bt,ce,device)):
            raise ValueError('invalid peak')
        b,c,d=bt>FLOOR,ce>FLOOR,device>FLOOR
        for i,hit in enumerate((b,c,d,b and d,c and d,b and c and d)):
            counts[i]+=hit
    if not samples:
        raise ValueError('no samples')
    return dict(zip(('bt','ce','device','bt_out','ce_out','both_out'),counts,strict=True))


def pick(sessions,owner,service):
    speakers=[s for s in sessions if s.ProcessId==owner]
    sinks=[s for s in sessions if s.ProcessId==service and s.DisplayName.endswith(' A2DP SNK)')]
    if not owner or not service or owner==service or len(speakers)!=1 or len(sinks)!=1:
        raise ValueError('unique CE and sink sessions required')
    pair=(sinks[0],speakers[0])
    if not all(s.InstanceIdentifier and s.State in (0,1) for s in pair):
        raise ValueError('expired audio session')
    return pair


def identity(endpoint,pair):
    def valid(volume,level):
        return not volume.GetMute() and 0<level<=1
    if (not endpoint.id or not valid(endpoint.EndpointVolume,endpoint.EndpointVolume.GetMasterVolumeLevelScalar())
            or any(not valid(s.SimpleAudioVolume,s.SimpleAudioVolume.GetMasterVolume()) for s in pair)):
        raise ValueError('protected output')
    return endpoint.id,*(s.InstanceIdentifier for s in pair)


def observe(name,pid,duration):
    if not __debug__ or not 2<=duration<=900:
        raise ValueError('bounded foreground measurement required')
    from oasis91_meter import snapshot, ROOT
    import comtypes
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation as Meter
    path=ROOT/name
    first=snapshot(path)
    owner=psutil.Process(pid)
    args=owner.cmdline()
    if (owner.name().lower()!='pythonw.exe' or args[-1] not in ('bt-rows','bt-uyvy') or
            Path(args[-2]).name!='oasis90_drive.py' or
            abs(owner.create_time()-path.stat().st_birthtime)>8 or
            ('seed ready '+args[-1]+' ').encode() not in path.read_bytes()[:120]):
        raise ValueError('desktop mismatch')
    service=psutil.win_service_get('Audiosrv').pid()
    def bind():
        if not owner.is_running() or psutil.win_service_get('Audiosrv').pid()!=service:
            raise ValueError('owner changed')
        endpoint=AudioUtilities.GetSpeakers()
        pair=pick(AudioUtilities.GetAllSessions(),pid,service)
        return endpoint,pair,identity(endpoint,pair)
    device,clients,initial=bind()
    master=device._dev.Activate(Meter._iid_,comtypes.CLSCTX_ALL,None).QueryInterface(Meter)
    bt,ce=(s._ctl.QueryInterface(Meter) for s in clients)
    start=monotonic()
    while monotonic()-start<duration:
        before=time()
        samples=[]
        for _ in range(20):
            samples.append((bt.GetPeakValue(),ce.GetPeakValue(),master.GetPeakValue()))
            sleep(.05)
        counts=signals(samples)
        if bind()[-1]!=initial:
            raise ValueError('endpoint or session changed')
        current=snapshot(path)
        if any(first[k]!=current[k] for k in ('boundary','auth','released','closed')):
            raise ValueError('projection changed')
        print(json.dumps(dict(begin=round(before,3),end=round(time(),3),t=current['t'],lcd=current['lcd'],
                              video=current['pc_video'],touch=current['touch'],n=len(samples),**counts)),flush=True)


if __name__=='__main__':
    log,pid,seconds=sys.argv[1:]
    observe(log,int(pid),int(seconds))
