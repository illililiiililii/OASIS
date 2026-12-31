"""Closed ARM input burst reaching the 32-entry size of the native queue."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import check_a011_partial as partial
from check_a011_source import ROOT,UNIT,PROJECTION_PIN,pinned_r4
from check_a011_pair import R4,R6


class Burst(partial.Partial):
    # Eight distinct contacts. Two MOVE samples per contact fit the real
    # two-waypoint coalescing policy and leave slot 32 for the final UP.
    gesture=tuple((action,40+85*i+delta,70+i*40) for i in range(8)
                  for action,delta in ((0,0),(2,20),(2,45),(1,45)))

    def setup(self,*args):
        super().setup(*args)
        self.replies=[]
        self.begin_ack=None

    def send_video(self,index):
        if index==0:self.begin_ack=self.ms
        return super().send_video(index)

    def video_reply(self,flags,message):
        if self.started_video and message[:2]==bytes([128,4]):
            assert len(self.replies)==self.video_acks
            self.replies.append(self.ms)
        return super().video_reply(flags,message)

    def check_reads(self,delays):
        assert delays==[21,100]+[21]*31

    def metrics(self):
        assert self.tested_ipc_timeout and len(self.touch_reports)==len(self.gesture)==32
        assert len(self.replies)==self.video_acks==self.projected
        delays=[x[1] for x in self.input_delays]
        self.check_reads(delays)
        times=[self.begin_ack]+self.replies
        gaps=[b-a for a,b in zip(times,times[1:])]
        assert min(gaps)>=0
        start=self.input_delays[0][0]
        return dict(touch_count=len(self.touch_reports),last_read_ms=self.input_delays[-1][0]-start,
                    last_read_by_ack=self.input_delays[-1][-1],
                    p95_ack_gap_ms=sorted(gaps)[(95*len(gaps)-1)//100],
                    max_ack_gap_ms=max(gaps),last_ack_gap_ms=gaps[-1],
                    final_ack_ms=times[-1]-times[0])


def measure(*args):
    data=[]
    class Trial(Burst):
        def setup(self,*values):
            super().setup(*values)
            data.append(self)

    with patch.object(partial,'Partial',Trial):
        rows=partial.checked(partial.run,*args)
    assert len(rows)==len(data)==9
    for row,g in zip(rows,data,strict=True):
        del row['touches']
        row.update(g.metrics())
    return rows


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['--r4'],['--r6']):
        raise ValueError('fixed isolated ARM comparisons only')
    if sys.argv[1]=='--r4':
        with pinned_r4():
            report=partial.candidate(measure)
        report['source']=R4
    else:
        assert sha256((ROOT/UNIT).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==PROJECTION_PIN[R6]
        report=partial.candidate(measure)
        report['source']=R6
    print(json.dumps(report,indent=2,allow_nan=False))
