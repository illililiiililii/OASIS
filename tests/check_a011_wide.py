"""Compare a negotiated axial swipe reply against the 12 frozen R9 motion traces."""
import json
import ssl
import sys

from check188_worker import _build,certificates
from check_a011_swipe import Moves,compare,reference


class Window(Moves):
    wide_moves=True

    def SendMessageTimeout(self,window,code,request,detail,flags,timeout,result,*extra):
        # The closed peer supplies only horizontal gestures in this test.
        # The real C++ queue is exercised independently in ce_manual_disconnect.
        if detail:
            assert (code,request,detail,flags,timeout)==(0x8002,0,0x4f415033,0,100)
        index=self.gesture_index
        rc=super().SendMessageTimeout(window,code,request,0x4f415032 if detail else 0,
                                      flags,timeout,result,*extra)
        if (detail and rc and index+1<len(self.gesture) and self.gesture_index==index+1):
            a,x,y=self.gesture[index]
            b,nx,ny=self.gesture[index+1]
            if a==b==2:
                assert y==ny and nx-x in (32,-33)
                assert self.word(result)==(4<<19)|(y<<10)|x
                # First two values outside the legacy signed interval.
                packed=0x50000000|((64 if nx>x else 63)<<19)|(y<<10)|x
                self.put(result,packed)
                self.pairs+=1
                self.gesture_index+=1
        return rc


def inspect():
    ref=reference('r9-swipe')
    def run(path):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        now=compare(path,files,ctx,window=Window)
        assert now['input_hash']==ref['input_hash'] and now['clock']==ref['clock']
        assert len(now['cases'])==len(ref['cases'])==12
        # The live peer records refusal times as tuples. Compare the same
        # JSON representation on both sides, preserving every field.
        rows=json.loads(json.dumps(now['cases'],allow_nan=False))
        for x,y in zip(rows,ref['cases'],strict=True):
            if y['pairs']:
                assert x==y,{k:(x.get(k),y.get(k)) for k in x.keys()|y.keys() if x.get(k)!=y.get(k)}
            else:
                assert x['pairs']==8 and x['reads']==25 and y['reads']==33
                for key in ('after','refusals','dx','picture_order','touch_count','video_ack',
                            'blit_count','last_blit_gap_ms','normal_playback_pass','accepted_session',
                            'accepted_bytes','acknowledgements','sha256','resets','resources_released'):
                    assert x[key]==y[key],key
                assert x['p95_blit_age_ms']<=y['p95_blit_age_ms']
                assert x['max_blit_gap_ms']<y['max_blit_gap_ms']
                assert x['up_ms'][-1]<y['up_ms'][-1]
                # Only the displacement differs from the adjacent in-range control.
                peer,=(c for c in ref['cases'] if c['dx']==(31 if x['dx']>0 else -32)
                       and c['after']==x['after'] and c['refusals']==x['refusals'])
                assert x==peer|{'dx':x['dx']},[k for k in peer if x[k]!=peer[k]]
        return now
    public,ctx,files=certificates()
    try:
        return _build(public,True,True,True,True,False,run,handoff=True,r7=True,r8=True,
                      r9=True,swipe=True)
    finally:
        files.clear()


if __name__=='__main__':
    if sys.argv[1:] or not __debug__:raise ValueError('fixed motion comparison only')
    print(json.dumps(inspect(),indent=2,allow_nan=False))
