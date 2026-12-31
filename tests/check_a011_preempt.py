"""Revoke the mock stock display at an RGB565 refusal. No CE device or DSP."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
from check188_worker import ce,ROOT
from check190_split import Split,BASE,emu
from check205_arm import checked,candidate


class Swap(Split):
    def setup(self,mode):
        self.mode_test=mode
        self.reject_rgb565=mode!='rgb'
        self.blocked=[]
        self.owned_dc=0
        self.wide=[]
        self.revocations=0

    def HeapAlloc(self,heap,flags,size,*args):
        if size==800*480*4:
            self.wide.append(self.video_acks)
            if self.camera_active:self.blocked.append(size)
        return super().HeapAlloc(heap,flags,size,*args)

    def GetDCEx(self,*args):
        assert not self.camera_active and not self.owned_dc
        self.owned_dc=super().GetDCEx(*args)
        return self.owned_dc

    def ReleaseDC(self,window,dc,*args):
        assert self.owned_dc==dc and dc
        self.owned_dc=0
        return super().ReleaseDC(window,dc,*args)

    def StretchDIBits(self,dc,*args):
        assert self.owned_dc==dc and not self.camera_active
        rc=super().StretchDIBits(dc,*args)
        if not rc and not self.revocations and self.mode_test.startswith('rear'):
            assert self.worker and self.rejected_rgb565 and not self.projected
            self.revocations+=1
            self.camera_active=True
        return rc

    def WaitForSingleObject(self,h,timeout,*args):
        if self.worker and self.camera_active and timeout and h==self.ready:
            assert not self.owned_dc
            self.camera_active=False
            # Next paint can negotiate RGB565 again only when no BGRA fallback ran.
            if not self.blocked:
                self.rejected_rgb565=False
                self.reject_rgb565=self.mode_test=='rear-reject'
        return super().WaitForSingleObject(h,timeout,*args)


def exercise(allocations,dll,creds,ctx):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    out={}
    for mode in ('rgb','reject','rear','rear-reject'):
        g=Swap(dll,creds,ctx,frames.copy(),False,False)
        g.setup(mode)
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189 or
                    g.camera_active or g.owned_dc)
        assert g.accepted==[g.guide*6] and g.credits==[6] and allocations=={(16,62052)}
        assert set(g.published189)==set(g.names)
        assert g.revocations==int(mode.startswith('rear'))
        assert g.video_acks==12 and g.projected==12-g.revocations
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert len(set(g.checks))==len(g.checks)
        out[mode]=dict(acks=g.video_acks,shown=g.projected,revoked=g.revocations,
                       bgra_alloc_ack=g.wide,bytes_during_rear=sum(g.blocked),
                       crc=g.checks,guide_bytes=len(g.accepted[0]),released=True)
        print(mode,g.projected,g.wide,g.blocked,len(g.checks),file=sys.stderr,flush=True)
    assert out['reject']['crc'][0]==out['rgb']['crc'][0]
    for mode in ('rear','rear-reject'):
        r=out[mode]
        assert r['crc'][0]==out['rgb']['crc'][0]
        if r['bytes_during_rear']:
            assert r['crc'][1:]==out['reject']['crc'][2:]
        elif mode=='rear':
            assert r['crc']==out['rgb']['crc']
        else:
            assert r['crc'][:2]==out['rgb']['crc'][:2]
            assert r['crc'][2:]==out['reject']['crc'][2:]
    return dict(motion=sha256(b''.join(frames)).hexdigest(),cases=out)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['--r6'],['--guard']):
        raise ValueError('compare private ARM receivers only')
    guard=sys.argv[1]=='--guard'
    build=ce.build
    def select(*args,**kwargs):
        unit='src/ce/ce_aa_video.c'
        path=ce.ROOT/unit
        if (ce.ROOT==ROOT or not ce.ROOT.name.startswith('receiver188-') or
            path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or path.samefile(ROOT/unit)):
            raise ValueError('private receiver build required')
        raw=path.read_bytes()
        assert raw==(ROOT/unit).read_bytes() and raw.count(b'#ifdef OASIS_RECHECK_565')==1
        if guard:path.write_bytes(b'#define OASIS_RECHECK_565 1\n'+raw)
        return build(*args,**kwargs)
    with patch.object(ce,'build',select):
        result=candidate(lambda *a:checked(exercise,*a))
    cases=result['session']['cases']
    assert cases['rgb']['bgra_alloc_ack']==[] and cases['reject']['bgra_alloc_ack']==[0]
    for mode in ('rear','rear-reject'):
        assert cases[mode]['bytes_during_rear']==(0 if guard else 1536000)
        assert cases[mode]['bgra_alloc_ack']==(([1] if mode=='rear-reject' else []) if guard else [0])
    print(json.dumps(result,indent=2))
