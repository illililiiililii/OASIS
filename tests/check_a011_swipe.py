"""R9. Cross both signed MOVE boundaries during a rejected USB prompt."""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check_a011_deadline import Moves,audio
from check_a011_handoff import reference
from check_a011_source import installed_r9


def compare(*args,window=Moves):
    base=reference('r9-input-pressure')['session']
    frames=tuple(audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in frames:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==base['input_hash']
    def fixed(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(frames)
    matrix=((1,6),(3,6),(3,7))
    result=[]
    for step in (31,32,-32,-33):
        runs=[]
        class Swipe(window):
            gesture=tuple((a,85+i*82+delta,55+i*50) for i in range(8)
                          for a,delta in ((0,-20 if step>0 else 20),(2,0),(2,step),(1,step)))

            def setup(self,*values):
                super().setup(*values)
                self.got=[]
                runs.append(self)

            def dispatch_secure(self,*values):
                before=len(self.touch_reports)
                rc=super().dispatch_secure(*values)
                if before!=len(self.touch_reports):
                    assert len(self.touch_reports)==before+1
                    self.got.append(self.ms)
                return rc

            def check_reads(self,delays):
                if -32<=step<=31 or getattr(self,'wide_moves',False):
                    super().check_reads(delays)
                    assert self.pairs==8
                else:
                    assert self.pairs==0 and delays==[21,100]+[21]*31
        with patch.object(audio,'Partial',Swipe),patch.object(audio.emu,'stress_frames',fixed):
            data=audio.checked(partial(audio.run_matrix,matrix=matrix),*args)
        for row,g in zip(data,runs,strict=True):
            b,=(x for x in base['cases'] if (x['after'],x['refusals'])==(g.after,g.budget))
            row.update(g.metrics())
            row.pop('touches')
            assert all(row[k]==b[k] for k in ('picture_order','blit_count','video_ack','touch_count',
                                             'acknowledgements','resources_released'))
            if row['original_complete']:
                assert row['sha256']==base['cases'][0]['sha256'] and row['accepted_bytes']==12288
            assert len(g.got)==32 and g.got==sorted(g.got) and g.touch_reports[-1][0]==1
            assert row['last_blit_gap_ms']==33
            start=g.input_delays[0][0]
            row.update(dx=step,up_ms=[t-start for t in g.got[3::4]])
            assert row['up_ms'][-1]>=row['last_read_ms']
            if g.pairs:
                for k in ('p95_blit_age_ms','max_blit_gap_ms','last_read_ms','sha256','accepted_session'):
                    assert row[k]==b[k]
            result.append(row)
            print('swipe',step,g.after,g.budget,g.pairs,g.session,row['up_ms'][-1],file=sys.stderr,flush=True)
    return dict(version='A011-R9' if window is Moves else 'R9-private-swipe',physical=False,installed=False,clock=base['clock'],
                input_hash=base['input_hash'],cases=result)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed closed ARM comparison only')
    report={}
    with installed_r9('Route205Packet',exercise=lambda *args:report.update(compare(*args))) as (_,files,raw):
        assert len(raw)==253440 and len(report['cases'])==12
    assert not files
    print(json.dumps(report,indent=2,allow_nan=False))
