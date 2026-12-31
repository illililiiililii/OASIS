"""Compare the first synthetic restart AU before WaveOut and in two recorded CE outputs."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import sys
from unittest.mock import patch

from check89_match import np,difference,match
from check89_pilot import clips,pin
from check172_pcm import Library,ASC,DIR
from check_a011_aac import worker,payload,R12,NEW
from check_a011_pair import sizing12
from check_a011_overlap import ROOT,TAG,TAGS,reference
from check_a011_route_open import fixed_peer,verify,emu
from check205_arm import checked


def markers(first,pcm,offset):
    # Cross-check four independent channel-difference windows. The first
    # packet is encoder priming and is never counted as a new music landmark.
    assert len(first)==4096 and offset>4096 and 4*(offset+1024)<=len(pcm)
    x=difference(first)
    y=difference(pcm[4*offset:4*(offset+1024)])
    assert not any(pcm[4*(offset-4096):4*offset])
    probes=np.array([np.interp(a+np.arange(192)*48000/44100,np.arange(len(x)),x)
                     for a in (0,256,512,768)])
    peaks=match(y,probes,44100)
    assert [p for p,_,_ in peaks]==[2,237,472,707]
    assert all(v>=.55 and other is None for _,v,other in peaks)
    return peaks


def recordings(first,frames):
    rows=[]
    for number,tag in [('2184',TAGS[64]),('2185',TAG)]:
        evidence=reference('r11-'+number+'-overlap')
        case,=evidence['cases']
        folder=ROOT/(tag+number)
        assert folder.resolve(strict=True)==folder
        raw=(folder/'closed89.json').read_bytes()
        assert sha256(raw).hexdigest()==case['closed'] and case['trial']==number
        r=json.loads(raw)
        assert r['pilot']['37']==pin(frames) and r['restart'] and r['goodbye'] and r['tls']
        pcm=(folder/'pilot44100.pcm').read_bytes()
        assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
        start=evidence['rejoin']['driver'][1]-1
        assert start%1024==0
        writes=[t for t,k,hz,n in r['wave'] if (k,hz,n)==(9,44100,4096)]
        assert len(writes)*4096==len(pcm)
        index=start//1024
        burst=writes[index-4:index]
        assert len(burst)==4 and burst==sorted(burst)
        assert writes[index-5]<evidence['rejoin']['restart']<burst[0]<=burst[-1]<writes[index]
        rows.append(dict(trial=number,closed=case['closed'],driver_offset=start,zero_frames=4096,
                         zero_burst_ticks=burst,positions_and_correlation=markers(first,pcm,start)))
    return rows


def before_wave(allocations,dll,creds,ctx,*,first,au,path,frames):
    from check194_extent import checked_image
    checked_image(dll.read_bytes(),254464,209920,r12=True)
    import pefile
    from check_a011_wave_boundary import Boundary
    mix=worker.mix
    def mount(g):
        assert g.prepared and sha256(path.read_bytes()).hexdigest()==NEW
        g.lc=Library.__new__(Library)
        g.lc.bind(path,g.cpu)
        g.audio_entry=g.lc.sym['entry50']-g.base
        assert g.run(g.audio_entry,(g.lc.base,1,0))==1
        with pefile.PE(data=dll.read_bytes()) as pe:
            g.boundary=Boundary(pe,lambda:g.ms)
        g.boundary.install(g.cpu,g.base,g.cpu.mem_read)
    class Restart(worker.Observed,mix.Peer):
        instances=[]
    with fixed_peer(frames),patch.object(mix,'Peer',Restart), \
         patch.object(mix.Current,'mount',worker.Native.mount), \
         patch.object(mix.Current,'LoadLibraryW',worker.Native.LoadLibraryW), \
         patch.object(mix.Dual,'mount_audio',mount),patch.object(mix,'packets',lambda:[au[7:]]*4), \
         redirect_stdout(StringIO()):
        mix.exercise(dll,creds,ctx,[x for x,_ in frames],prepared=True,compact=True,omit_repeat=True)
    g,=Restart.instances
    assert g.music==au and allocations=={(4,15972)}
    assert not (g.signals189 or g.handles or g.allocations or g.wave_opened or g.wave_slots)
    assert g.authenticated and g.exited and g.video_acks==len(g.checks)==12
    assert len(g.accepted)==3 and g.accepted[-1]==first[:3840] and any(g.accepted[-1])
    rows=g.boundary.finish()
    assert len(rows)==3
    for block,row in zip(g.accepted,rows,strict=True):
        assert row['result']==0 and row['sha256']==sha256(block).hexdigest()
        assert row['frames']==960 and row['nonzero']==bool(any(block))
    return dict(restart_pcm_sha256=sha256(g.accepted[-1]).hexdigest(),submitted_frames=960,
                video_ack=g.video_acks,slot_bytes=15972)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed synthetic input only')
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(x for x,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    path=DIR/'i30lc50.dll'
    assert path.read_bytes()==payload(R12)
    source=clips(37)
    decoder=Library(path)
    assert decoder.start(ASC)==0
    first=decoder.decode(source[0],True)
    assert decoder.stop()==0
    decoder.detach()
    records=recordings(first,source)
    def exercise(*args):
        return checked(lambda *a:before_wave(*a,first=first,au=source[0],path=path,frames=frames),*args)
    result=verify(exercise,swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True)
    assert result['composition']==sizing12()['sources'] and result['identity']=='temporary laboratory'
    return dict(physical=False,synthetic=True,speaker_verified=False,receiver=R12,decoder=NEW,
                input_sha256=pin(source),first_decoded_sha256=sha256(first).hexdigest(),
                receiver_test=result['session'],r11_recordings=records)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
