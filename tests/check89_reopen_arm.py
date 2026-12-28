"""Repeated PC ARM opens in one process. No CE, phone, physical DSP or driver."""
import json,os
from hashlib import sha256
from pathlib import Path
from check89_arena import Machine,packets,ce,decoder,planar_bytes,av,UC_HOOK_CODE,WORK,BASE
from oasis_stream23_arm import ALLOC,INIT,DECODE,CLEANUP,FREE,TRAILER
from oasis88_package import DOC

PIN='6fa12d7e4e84f233fd46ab08346a99e56532f53f43285da88a6d88cf4c366274'


def run(rounds=128):
    if not __debug__ or not 1<=rounds<=128:raise ValueError('bounded offline ARM run only')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    path=WORK/'astra89/lease89arena/stream23/isolated-field-diagnostic-batch'
    abi=json.loads((path/'abi.json').read_bytes())['i30usb.dll']
    assert path.resolve()==path and abi['vid1_stream23'] and not abi.get('device_build')
    assert sha256((path/'i30usb.dll').read_bytes()).hexdigest()==PIN
    q=Machine(path,'nonblack')
    q.reject,q.gop,q.packets=-1,4,list(packets(31,30,4))[:2]
    codec=decoder()
    refs=[planar_bytes(codec.decode(av.Packet(x))[0]) for x in q.packets]
    q.mount()
    step=q.table10['decoder_step']
    q.cpu.hook_add(UC_HOOK_CODE,q.capture_planes,begin=step,end=step)
    assert not q.allocations and not q.loaded
    mark=q.heap_next
    retained={}
    peaks={}
    busy=0
    idle=[]
    pictures=sha256()
    for turn in range(rounds):
        assert not (q.buffers or q.claim_open or q.device_open or q.loaded)
        assert q.allocations==retained and all(a+n<=mark for a,n in retained.items())
        # Reuse only the now-free suffix of the test double's monotonic
        # allocator. Do not erase stale heap bytes or live codec allocations.
        q.heap_next=mark
        deny=turn%8==3
        q.mode='dmb-busy' if deny else 'nonblack'
        # External simulated DMB ownership lasts through close on denied turns.
        if deny:
            q.device_open=True
            busy+=1
        q.decodes=0  # New test producer. The guest session is not reset.
        q.frames=[bytes([turn+1,i+42])*384000 for i in range(2)]
        begin=len(q.commands())
        video=q.open_decoder()
        assert video and q.play(video,q.packets)==(refs if deny else q.frames)
        assert q.open_attempts==turn+1 and q.decodes==(0 if deny else 2)
        assert len(q.buffers)==(0 if deny else 2) and q.claim_open==bool(not deny)
        assert q.device_open and not any(q.cpu.mem_read(TRAILER,64))
        for pic in q.outputs:pictures.update(pic)
        # Only discard the test observer's full-frame history after comparison.
        q.outputs.clear()
        peaks[q.mode]=max(peaks.get(q.mode,0),sum(q.allocations.values()))
        q.close(video)
        assert not q.claim_open and not q.buffers and q.device_open==deny and not q.loaded
        assert q.commands()[begin:]==([] if deny else [ALLOC,ALLOC,INIT,DECODE,DECODE,CLEANUP,FREE,FREE])
        if deny:q.device_open=False
        if turn==3:
            assert list(q.allocations.values())==[4*1024*1024]
            retained=dict(q.allocations)
            mark=q.heap_next
        assert q.allocations==retained
        idle.append(sum(q.allocations.values()))
        if (turn+1)%16==0:print('cycles',turn+1,busy,idle[-1],flush=True)
    assert q.run(q.entry,(BASE,0,0))==1 and not q.allocations and not q.loaded
    assert not q.device_open and not q.claim_open and not q.buffers
    return dict(physical=False,image=PIN,rounds=rounds,mock_frames=(rounds-busy)*2,
                software_frames=busy*2,compared=rounds*2,output=pictures.hexdigest(),
                attempts=q.open_attempts,alloc=q.commands().count(ALLOC),free=q.commands().count(FREE),
                init=q.commands().count(INIT),cleanup=q.commands().count(CLEANUP),
                max_live_heap_after_push=peaks,idle_transitions=[[i+1,n] for i,n in enumerate(idle)
                    if not i or idle[i-1]!=n],after_detach=len(q.allocations))


if __name__=='__main__':
    report=run()
    target=DOC/'oasis89'/'reopen89.json'
    data=(json.dumps(report,indent=2)+'\n').encode()
    if target.exists():assert data==target.read_bytes()
    else:
        with target.open('xb') as stream:stream.write(data)
    print(report)
