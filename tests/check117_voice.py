"""Use the .061 guidance device on a closed CE guest and verify its destination."""
import sys,json
from unittest.mock import patch
from check109_present import Drain109,ROOT,TAG,TRACE,renderer,main
from check89_guest import Streams
from check105_compare import grade,audit

PREFIX=TAG+'WaitPresentWorkerVoice'


class Voice117(Drain109):
    """No fallback. End the private test if the selected format is unavailable."""
    before117=None
    def publish_frame(self):
        super().publish_frame()
        if self.phase=='projected' and not self.phone_port.discovery:
            now=self.clock_ticks()
            if self.before117 is None:
                self.before117=now
            elif now-self.before117>60*renderer.v.GUEST_TICKS_PER_SECOND:
                self.stop_reason='voice117-discovery-timeout'
                self.closing.set()


class Streams117(Streams):
    def __init__(self,clock):
        super().__init__(clock)
        self.devices=[]

    def open_stream(self,handle,device,fmt,bits):
        info=(device,fmt.rate,fmt.channels,bits)
        print('opened117',info,flush=True)
        assert info==(1,44100,2,16)
        self.devices.append(info)
        super().open_stream(handle,device,fmt,bits)


def run(n,*,refill=False,deep=False):
    tag=PREFIX+('RefillDeep' if deep else 'Refill' if refill else '')+n
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh closed PC trial required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(tag,'retire','stages',guest=Voice117,home=True,renderer=56)


def compare(n,*,refill=False,deep=False):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered private CE evidence required')
    reports=[]
    for candidate,number in [(False,'1'),(True,n)]:
        voice=candidate or refill or deep
        active=deep or (refill and candidate)
        extended=deep and candidate
        result=audit(number,waiting=True,present109=True,worker='Worker',guidance117=voice,refill120=active,deep121=extended)
        base=PREFIX if voice else TAG+'WaitPresentWorker'
        folder=ROOT/(base+('RefillDeep' if extended else 'Refill' if active else '')+number)
        data=json.loads((folder/'closed89.json').read_bytes())
        trace=(folder/'test.serial.log').read_bytes()
        for mark in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
            assert trace.count(mark)==1
        end,=[m[0] for m in data['ledger'] if m[1:]==['rx',0,16,'']]
        assert 0<=data['end']-end<2_001_307
        images=[e['image'] for e in data['navi']['events']]
        if candidate:
            assert images==old_images
            assert data['guidance117']==[[1,44100,2,16]]
            for key in ('video_au_digest','channels','guide','video','goodbye','clock_hz'):
                assert result[key]==before[key]
            assert [x['sha256'] for x in data['surfaces']]==frames
        else:
            before=result
            old_images=images
            frames=[x['sha256'] for x in data['surfaces']]
        reports.append(dict(**grade(data,result),media_bytes=data['capture'].get('dma_media_bytes',0),
                            guidance_bytes=data['capture'].get('dma_guidance_bytes',0),
                            idle_requests=data['idle_requests'],pending=data['pending_at_exit'],
                            failed_reads=trace.count(b'ReadDMA failed'),
                            goodbye_ms=round((data['end']-end)*1000/32768,3),
                            post_dma_peak=result['post_dma']['peak'],
                            active=result['post_dma']['hits20ms']))
    return dict(**({'deep121':True} if deep else {'refill120':True} if refill else {}),synthetic=True,physical=False,matched_frames=len(frames),before=reports[0],
                after=reports[1],signal=result)


if __name__=='__main__':
    from check117_voice import run as launch
    action,n=sys.argv[1:]
    if action in ('run','refill120','deep121'):
        launch(n,refill=action=='refill120',deep=action=='deep121')
    elif action in ('compare','compare120','compare121'):
        print(json.dumps(compare(n,refill=action=='compare120',deep=action=='compare121'),indent=2))
    else:
        raise ValueError('run or compare')
