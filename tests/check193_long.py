"""Closed ARM receiver with continuous motion and credit-paced long guidance."""
from array import array
from hashlib import sha256
import json
from time import perf_counter_ns
import subprocess
import sys
from unittest.mock import patch
from check188_worker import ROOT,ce

from check190_split import Split,Bench,BASE,check,emu


def signal(sizes):
    assert all(n>0 and n%2==0 for n in sizes)
    mono=array('h',[(i*377%18019)-9009 for i in range(sum(sizes)//2)])
    prior=mono[0]
    expected=array('h')
    for x in mono:
        for phase in (1,2,3):
            v=int((prior*(3-phase)+x*phase)/3)
            expected.extend([v,v])
        prior=x
    packets=[]
    pos=0
    for n in sizes:
        packets.append(mono[pos:pos+n//2].tobytes())
        pos+=n//2
    return packets,expected.tobytes()


class Long(Split):
    def setup(self,sizes):
        self.packets,self.reference=signal(sizes)
        self.guide=self.packets[0]
        self.windows=[]
        self.submissions=[]
        self.held=[]
        self.video_open=False

    def send_video(self,index):
        self.sent=perf_counter_ns()
        Bench.send_video(self,index)
        self.held.append(self.wave_opened)

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        if not rc:
            self.submissions.append([self.video_acks,self.ms])
        return rc

    def close_prompt(self):
        self.service_frame(bytes([128,2]),6)

    def dispatch_secure(self,ch,flags,msg):
        if ch==6 and msg[:2]==bytes([128,3]):
            super().dispatch_secure(ch,flags,msg)
            assert not self.video_open
            self.video_open=True
            self.service_frame(bytes([0,7,8,0,16,3]),3,4)
            return
        if ch==6 and msg[:2]==bytes([128,4]):
            assert msg==bytes([128,4,8,12,16,1]) and len(self.credits)<len(self.packets)
            self.credits.append(6)
            self.windows.append([self.video_acks,self.ms,len(self.accepted)])
            if len(self.credits)<len(self.packets):
                self.service_frame(bytes(10)+self.packets[len(self.credits)],6)
            else:
                self.close_prompt()
            return
        return super().dispatch_secure(ch,flags,msg)


def run(dll,creds,ctx,sizes,*,peer=Long,n=42):
    frames=[f for f,_ in emu.stress_frames(30,n,motion=True)]
    g=peer(dll,creds,ctx,frames,False,False)
    g.setup(sizes)
    g.mount()
    try:
        g.attach()
    except Exception:
        print(g.debug[-6:],g.credits,g.projected,len(g.accepted),g.windows,flush=True)
        raise
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==n
    assert set(g.published189)==set(g.names) and g.credits==[6]*len(g.credits) and len(g.credits)<=len(sizes)
    assert g.windows and g.windows[-1][0]<n and g.submissions[-1][0]>0
    actual=b''.join(g.accepted)
    ref=g.reference+bytes(-len(g.reference)%3840)
    first=next((i for i,(a,b) in enumerate(zip(actual,ref)) if a!=b),None)
    assert len(actual)%3840==0
    differences=[]
    for i,block in enumerate(g.accepted):
        r=i*3840
        if block!=ref[r:r+3840]:
            differences.append([i,ref.find(block[:48]),block[:12].hex(),ref[r:r+12].hex()])
    detail=dict(first_difference=first,differences=differences)
    if first is not None:
        detail['first_bytes']=[x[first:first+24].hex() for x in (actual,ref)]
    consumed=0
    gaps=[]
    for i,block in enumerate(g.accepted):
        source=g.reference[consumed:consumed+3840]
        shared=next((j for j in range(0,len(source),4) if block[j:j+4]!=source[j:j+4]),len(source))
        if any(block[shared:]):
            detail['unaligned']=i
            break
        consumed+=shared
        if shared<3840:
            gaps.append([i,(3840-shared)//4])
    return dict(**detail,sizes=sizes,acks=g.windows,submitted=g.submissions,
                complete=actual==ref and g.credits==[6]*len(sizes) and not g.held[-1],
                all_credits=g.credits==[6]*len(sizes),padding=gaps,
                compared_samples=consumed//4,lost_samples=(len(g.reference)-consumed)//4,
                expected=len(ref),actual=len(actual),missing_samples=max(0,len(g.reference)-len(actual))//4,
                reference=sha256(ref).hexdigest(),output=sha256(actual).hexdigest(),
                video=g.projected,distinct=len(set(g.checks)),video_ack=g.video_acks,
                last_held=max((i for i,v in enumerate(g.held) if v),default=-1))


def pair(*args):
    cases=[]
    for count in (10,12):
        row=run(*args,[2048]*count)
        cases.append(row)
    return cases


def baseline(exercise):
    build=ce.build
    def selected(*args,**kw):
        for unit in ('ce_aa_projection.c','experiments/ce_guidance_channels.h'):
            path=ce.ROOT/'src/ce'/unit
            assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
            path.write_bytes(subprocess.check_output(
                ['git','show','93aeded6:src/ce/'+unit],cwd=ROOT))
        return build(*args,**kw)
    with patch.object(ce,'build',selected):
        return check(exercise,split=True,idle=True)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['prior']):
        raise ValueError('prior or current only')
    result=baseline(pair) if len(sys.argv)>1 else check(pair,split=True,idle=True)
    print(json.dumps(result,indent=2))
    if len(sys.argv)==1:
        assert all(x['complete'] for x in result['session'])
