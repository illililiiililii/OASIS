"""Follow the split music/USB lease past a partial guide refusal and focus return."""
from functools import partial
import json
import sys
from unittest.mock import patch

import check_a011_retry_timing as timing
from check_a011_lease import FLAGS,AudioPreemption
from check_a011_retry_input import driver,runner


class ReturnPanel(timing.Panel):
    def setup(self,*args):
        super().setup(*args)
        self.history=[]
        self.stopped_at=self.released_at=self.granted_at=None
        self.opens=0

    def waveOutOpen(self,handle,device,fmt,callback,instance,flags,*args):
        rc=super().waveOutOpen(handle,device,fmt,callback,instance,flags,*args)
        if not flags and not rc:
            self.opens+=1
        return rc

    def send_video(self,index):
        bits=sum(FLAGS[self.names[h-0x6200]] for h,v in self.signals189.items() if v)
        assert all(0<=h-0x6200<len(self.names) for h in self.signals189)
        assert bits&~18==137 and bool(bits&16)==self.wave_opened
        assert len(self.wave_slots)==16*self.wave_opened and index==len(self.history)
        self.history.append(bits)
        if self.credits and not self.wave_opened and self.stopped_at is None:
            assert self.credits==[6] and self.opens==self.resets==1+len(self.losses)
            self.stopped_at=index
            self.service_frame(bytes([0,18,8,4]))
        elif self.released_at is not None and self.granted_at is None and index==self.stopped_at+1:
            assert not self.wave_opened
            self.service_frame(bytes([0,18,8,1]))
        super().send_video(index)

    def dispatch_secure(self,ch,flags,msg):
        if not ch and self.stopped_at is not None and msg[:2]==bytes([0,19]):
            assert flags==11 and not self.wave_opened and not self.signals189.get(0x6203)
            if self.released_at is None:
                assert msg==bytes([0,19,8,3,16,0])
                self.released_at=self.video_acks
            else:
                assert self.granted_at is None and msg==bytes([0,19,8,6,16,0])
                self.granted_at=self.video_acks
            return
        return super().dispatch_secure(ch,flags,msg)

    def metrics(self):
        m=super().metrics()
        assert self.stopped_at is not None and self.released_at is not None and self.granted_at is not None
        assert self.stopped_at<=self.released_at<=self.granted_at<len(self.history)-2
        assert self.opens==self.resets==1+len(self.losses)
        assert self.history[0]&16 and all(v==139 for v in self.history[self.stopped_at:])
        assert not self.signals189
        samples=self.history+[0]
        # Keep the original per-run ARM instruction cap and the 13-sample
        # reader. Overlap one sample so every adjacent transition is replayed.
        edges=[]
        for start in range(0,len(samples)-1,12):
            group=samples[start:start+13]
            AudioPreemption().run_arm('ce_a011_lease.c','-DA011_SAMPLES='+','.join(map(str,group)))
            edges.extend(zip(group,group[1:]))
        assert edges==list(zip(samples,samples[1:]))
        return dict(m,stopped=self.stopped_at,released=self.released_at,granted=self.granted_at,
                    opens=self.opens,snapshots=len(samples),after_return=len(self.history)-self.granted_at-1,
                    status_runs=[[i,v] for i,v in enumerate(samples) if not i or v!=samples[i-1]])


class OpeningPanel(ReturnPanel):
    def waveOutOpen(self,handle,device,fmt,callback,instance,flags,*args):
        def observe():
            bits=sum(FLAGS[self.names[h-0x6200]] for h,v in self.signals189.items() if v)
            assert bits&~2==129 and not self.wave_slots
        if not flags:observe()
        rc=super().waveOutOpen(handle,device,fmt,callback,instance,flags,*args)
        if not flags:observe()
        return rc


def run(*,wave_open=False):
    base=timing.reference('r10-guide-display')['session']
    matrix=((1,7),(3,10),(3,99))
    if wave_open:matrix+=((1,99),)
    check=partial(timing.collect,baseline=base,matrix=matrix,exact=False)
    with patch.object(timing,'Panel',OpeningPanel if wave_open else ReturnPanel):
        result=runner.verify(check,swipe=True,display_retry=True,retry_read=True,wave_open=wave_open)
    assert not any(result[k] for k in ('physical','installed','release'))
    summaries=[c['summary'] for c in result['session']['cases']]
    if wave_open:
        expected=timing.reference('r11-route-open')
        prior=timing.reference('r10-retry-route')
        assert result['composition']==expected['sources']
        assert result['usb_cases']==prior['usb_cases'] and result['controls']==expected['controls']
        assert json.loads(json.dumps(summaries[:3]))==prior['session']['cases']
        assert [s['normal_playback_pass'] for s in summaries]==[True,True,False,False]
        for s in summaries[2:]:
            assert not s['original_complete'] and s['resources_released']
            assert s['lost_sessions']==6 and s['accepted_session']==18 and s['video_ack']==180
            assert s['opens']==7 and s['after_return']>0
    else:
        assert result['composition'][driver.UNIT]=='cec42b6b829d1500dc91daccef93a6b2fe96fda4818414ae5ab55d041af05448'
        assert [s['normal_playback_pass'] for s in summaries]==[True,True,False]
    result['session']=dict(cases=summaries,input_hash=base['input_hash'],speaker_verified=False)
    return result


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--wave-open']):raise ValueError('closed peers only')
    print(json.dumps(run(wave_open=bool(sys.argv[1:])),indent=2,allow_nan=False))
