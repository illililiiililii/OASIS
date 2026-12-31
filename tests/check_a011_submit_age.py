"""Localize touch IPC relative to actual worker submission in the isolated ARM fixture."""
import json
import sys
from unittest.mock import patch

import check_a011_retry_timing as timing
from check_a011_pair import sizing12

CASES=((3,0),(1,1),(3,4),(1,10))


def divide(sent,ready,blit,ack,reads):
    if not sent<=ready<=blit<=ack:
        raise ValueError('worker sequence changed')
    before=after=0
    last=None
    for tick,elapsed,*_ in reads:
        if elapsed<=0 or (last is not None and tick<last):
            raise ValueError('invalid IPC interval')
        last=tick+elapsed
        if tick<ready<last:
            raise ValueError('owner submitted during synchronous read')
        before+=max(0,min(last,ready)-max(tick,sent))
        after+=max(0,min(last,blit)-max(tick,ready))
    return before,after


def collect(path,*args):
    runs=[]
    class Submit(timing.Panel):
        def setup(self,*values):
            super().setup(*values)
            self.submits=[]
            runs.append(self)

        def EventModify(self,h,op,*values):
            if op==3 and h==self.ready and not self.worker and self.video_acks<len(self.frames):
                self.submits.append(self.ms)
            return super().EventModify(h,op,*values)

    baseline=timing.reference('r10-retry-input')['session']
    with patch.object(timing,'Panel',Submit):
        data=timing.collect(path,*args,baseline=baseline,matrix=CASES,exact=True)
    out=[]
    for case,run,g in zip(CASES,data['cases'],runs,strict=True):
        edges=[]
        for seq,(frame,stamp) in enumerate(zip(run['frames'],g.submits,strict=True),1):
            start,display,ack,wait=frame
            ready=stamp-g.begin_ack
            before,after=divide(start,ready,display,ack,run['reads'])
            assert before+after==wait
            if wait:
                edges.append([seq,start,ready,display,ack,before,after])
        assert len(g.submits)==run['summary']['video_ack']==36 and edges
        out.append(dict(case=case,order=run['summary']['picture_order'],frames=len(g.submits),
                        peak_gap=run['summary']['max_blit_gap_ms'],intersected=edges))
    return dict(clock=data['clock'],input_hash=data['input_hash'],cases=out,
                columns=['frame','sent','submitted','blit','ack','ipc_before_submit','ipc_after_submit'])


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed ARM comparison only')
    raw=timing.runner.verify(collect,swipe=True,display_retry=True,retry_read=True,
                             wave_open=True,version_return=True)
    assert raw['composition']==sizing12()['sources']
    assert not any(raw[k] for k in ('physical','installed','release'))
    assert len(raw['usb_cases'])==26 and raw['controls']==10
    return dict(physical=False,installed=False,release=False,**raw['session'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
