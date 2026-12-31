"""Compare slow display IPC fairly using the same immutable moving picture packets."""
import gc
from hashlib import sha256
import json
import sys
from unittest.mock import patch
import check_a011_burst as burst
from check188_worker import ce,ROOT
from check_a011_source import UNIT,PROJECTION_PIN
from check_a011_pair import R6
from check_a011_handoff import reference


class Trace(burst.Burst):
    def setup(self,*args):
        super().setup(*args)
        self.arrivals=[]
        self.blits=[]

    def send_video(self,index):
        assert index==len(self.arrivals)
        self.arrivals.append(self.ms)
        return super().send_video(index)

    def StretchDIBits(self,*args):
        rc=super().StretchDIBits(*args)
        assert rc==1 and self.projected==len(self.blits)+1
        self.blits.append(self.ms)
        return rc

    def metrics(self):
        out=super().metrics()
        times=[self.begin_ack]+self.replies
        gaps=[b-a for a,b in zip(times,times[1:])]
        assert len(self.blits)==len(self.arrivals)==len(self.checks)==len(self.replies)
        ages=[end-start for start,end in zip(self.arrivals,self.blits,strict=True)]
        intervals=[b-a for a,b in zip(self.blits,self.blits[1:])]
        assert min(ages)>=0 and min(intervals)>=0
        longest=gaps.index(max(gaps))
        delays=[r for r in self.input_delays if r[3]==longest]
        print('ACK gap',self.after,self.budget,out['max_ack_gap_ms'],out['last_read_ms'],
              'PCM',self.session,'inputs',len(delays),file=sys.stderr,flush=True)
        return dict(**out,picture_order=sha256(repr(self.checks).encode()).hexdigest(),
                    first_blit_ms=ages[0],last_blit_age_ms=ages[-1],
                    p95_blit_age_ms=sorted(ages)[(95*len(ages)-1)//100],
                    max_blit_gap_ms=max(intervals),last_blit_gap_ms=intervals[-1],
                    blit_count=len(self.blits),before_ack=sum(b<a for a,b in zip(self.replies,self.blits)),
                    peak_after=longest,peak_reads=len(delays),
                    peak_ipc_ms=sum(r[1] for r in delays))


def run(source,packets):
    build=ce.build
    def select(*args,**kwargs):
        path=ce.ROOT/UNIT
        if (ce.ROOT==ROOT or not ce.ROOT.name.startswith('receiver188-') or
            path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or path.samefile(ROOT/UNIT)):
            raise ValueError('private receiver build required')
        raw=path.read_bytes().replace(b'\r\n',b'\n')
        assert sha256(raw).hexdigest()==PROJECTION_PIN[R6]
        if source=='budget':
            old=b'if (video->external91 && video->busy_deadline) break;'
            assert raw.count(old)==1
            path.write_bytes(raw.replace(old,b'if ((video->external91 && video->busy_deadline) || GetTickCount()-now>=20U) break;'))
        else:
            assert source=='r6'
        return build(*args,**kwargs)
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    with patch.object(ce,'build',select),patch.object(burst,'Burst',Trace), \
            patch.object(burst.partial.emu,'stress_frames',frozen):
        result=burst.partial.candidate(burst.measure)
    assert not (result['installed'] or result['physical'] or result['release'])
    assert len(result['usb_cases'])==26 and result['controls']==10
    rows=result['session']
    for row in rows:
        row['lost_sessions']=len(row.pop('losses'))
        del row['refusal_times']
    gc.collect()
    return dict(sizes=result['sizes'],cases=rows)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('one private comparison')
    packets=tuple(burst.partial.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for packet,_ in packets:
        digest.update(len(packet).to_bytes(4,'little'))
        digest.update(packet)
    before=run('r6',packets)
    for old,now in zip(reference('r6-burst')[R6],before['cases'],strict=True):
        assert old=={k:now[k] for k in old}
    after=run('budget',packets)
    for a,b in zip(before['cases'],after['cases'],strict=True):
        for key in ('after','refusals','picture_order','video_ack','blit_count','touch_count','acknowledgements',
                    'resources_released','normal_playback_pass','accepted_bytes'):
            assert a[key]==b[key],key
        if a['original_complete']:assert a['sha256']==b['sha256']
    print(json.dumps(dict(physical=False,installed=False,clock='simulated ms',
                          output='peer send to mocked StretchDIBits return, not LCD scanout',
                          input_hash=digest.hexdigest(),before=before,after=after),indent=2))
