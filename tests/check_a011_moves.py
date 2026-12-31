"""Compare batched MOVE replies against the frozen 32-input R6 fixture."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
import check_a011_input_budget as base
from check_a011_source import ROOT,UNIT,PROJECTION_PIN
from check_a011_pair import R6
from check188_worker import ce


class Moves(base.Trace):
    legacy=False

    def setup(self,*args):
        super().setup(*args)
        self.pairs=0

    def SendMessageTimeout(self,window,code,request,detail,flags,timeout,result,*extra):
        assert detail in (0,0x4f415032)
        if detail:assert request==0 and code==0x8002
        i=self.gesture_index
        rc=super().SendMessageTimeout(window,code,request,0,flags,timeout,result,*extra)
        if (not self.legacy and rc and detail and i+1<len(self.gesture)
                and self.gesture_index==i+1):
            first,x,y=self.gesture[i]
            second,nx,ny=self.gesture[i+1]
            if first==second==2 and -32<=nx-x<=31 and -32<=ny-y<=31:
                assert self.word(result)==(4<<19)|(y<<10)|x
                self.put(result,0x80000000|((ny-y+32)<<25)|((nx-x+32)<<19)|(y<<10)|x)
                self.gesture_index+=1
                self.pairs+=1
        return rc

    def check_reads(self,delays):
        if self.legacy:
            assert self.pairs==0
            return super().check_reads(delays)
        assert self.pairs>0 and self.pairs<=8
        assert delays==[21,100]+[21]*(31-self.pairs)

    def metrics(self):
        return dict(**super().metrics(),pairs=self.pairs,reads=len(self.input_delays))


def select(build):
    def private(*args,**kwargs):
        assert ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        for name in (UNIT,'src/ce/ce_aa_native_display.cpp'):
            path=ce.ROOT/name
            if path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or path.samefile(ROOT/name):
                raise ValueError('private receiver build required')
            assert path.read_bytes()==(ROOT/name).read_bytes()
            if name!=UNIT:
                path.write_bytes(b'#define OASIS_MOVE_PAIR 1\n'+path.read_bytes())
                continue
            raw=path.read_bytes().replace(b'\r\n',b'\n')
            assert sha256(raw).hexdigest()==PROJECTION_PIN[R6]
            before=b'    for (unsigned i = 0; i < 4; ++i) {\n        if (!touch_window(video, I30_TOUCH_READ, &sample)) {'
            for old,new in (
                (b'static int poll_touch(void *opaque)\n{',
                 b'#include "experiments/touch_read.inc"\nstatic int poll_touch(void *opaque)\n{'),
                (before,b'    uint32_t pending=0;\n    for (unsigned i = 0; i < 4; ++i) {\n        if (!read_moves(video,i,&sample,&pending)) {'),
                (b'if (video->external91 && video->busy_deadline) break;',
                 b'if (!pending && video->external91 && video->busy_deadline) break;')):
                assert raw.count(old)==1
                raw=raw.replace(old,new)
            path.write_bytes(raw)
        return build(*args,**kwargs)
    return private


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--legacy']):
        raise ValueError('private receiver test only')
    Moves.legacy=bool(sys.argv[1:])
    ref=base.reference('r6-input-blit')
    packets=tuple(base.burst.partial.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for packet,_ in packets:
        digest.update(len(packet).to_bytes(4,'little'))
        digest.update(packet)
    assert ref['input_hash']==digest.hexdigest()
    with patch.object(ce,'build',select(ce.build)),patch.object(base,'Trace',Moves):
        after=base.run('r6',packets)
    for a,b in zip(ref['before']['cases'],after['cases'],strict=True):
        for key in ('after','refusals','picture_order','video_ack','blit_count','touch_count',
                    'acknowledgements','resources_released','normal_playback_pass','accepted_bytes'):
            assert a[key]==b[key],key
        assert a['sha256']==b['sha256']
        if Moves.legacy:
            assert b['reads']==33 and b['pairs']==0
            assert a=={key:b[key] for key in a}
        else:
            assert b['reads']==25 and b['pairs']==8
            assert b['last_read_ms']<a['last_read_ms'] and b['max_blit_gap_ms']<a['max_blit_gap_ms']
            assert b['p95_blit_age_ms']<=a['p95_blit_age_ms']
            assert b['last_blit_gap_ms']==a['last_blit_gap_ms']==33
            assert b['accepted_session']==a['accepted_session']
    print(json.dumps(dict(physical=False,installed=False,clock=ref['clock'],output=ref['output'],
                          input_hash=digest.hexdigest(),**after),indent=2,allow_nan=False))
