"""VID23-only ARM replays: stale work racing input assembly and request publication."""
from check89_retire_arm import (Machine, TRAILER, OUTPUT, DECODE, FREE, CLEANUP, ce,
    packets, av, decoder, planar_bytes, BASE, UC_HOOK_CODE, UC_HOOK_MEM_WRITE,
    sha256, gc, json, os, Path, sys, WORK)
from oasis_stream23_arm import INPUT,INIT,INPUT_PA

POISON=0x12345678


def case(build,when,job,base,p,refs):
    retry=job=='retry'
    prior={'first':0,'retry':1,'second':1,'third':2}[job]
    frame=prior-int(retry)
    q=Machine(build,'retry' if retry else 'nonblack')
    q.reject,q.gop,q.packets=-1,4,p
    q.frames=[bytes([i+1,42])*384000 for i in range(len(p))]
    q.mount()
    step=q.table10['decoder_step']
    q.cpu.hook_add(UC_HOOK_CODE,q.capture_planes,begin=step,end=step)
    video=q.open_decoder()
    slot=TRAILER+(prior%2)*32
    target=slot+(0 if when=='copy-start' else 28)
    trigger=INPUT if when.startswith('copy') else slot+8
    writes=[]
    def inject(cpu,access,at,width,value,user):
        if writes or q.decodes!=prior:return
        if trigger!=INPUT and INIT not in q.commands():
            # Fresh private trailer zeroing is before INIT, not publication.
            assert job=='first' and not base and not value and not prior and at==trigger
            return
        if trigger!=INPUT:assert value==INPUT_PA and width==4
        assert not q.word(target) and q.commands().count(INIT)==1
        if trigger==INPUT:assert not any(cpu.mem_read(TRAILER,64))
        writes.append(at)
        q.put(target,POISON)
    q.cpu.hook_add(UC_HOOK_MEM_WRITE,inject,begin=trigger,end=trigger)
    for i in range(frame+1):
        assert q.send(video,p[i])==1
    assert writes==[trigger],(when,job,writes)
    assert q.outputs[:frame]==q.frames[:frame]
    assert q.outputs[frame:]==[q.frames[frame] if base else refs[frame]],(when,job,q.decodes)
    q.close(video)
    if base:
        assert q.commands()[-3:]==[CLEANUP,FREE,FREE] and q.decodes==prior+1
        assert not q.device_open and not q.claim_open and not q.buffers
    else:
        assert q.decodes==prior and FREE not in q.commands() and CLEANUP not in q.commands()
        assert q.claim_open and q.device_open and len(q.buffers)==2 and q.word(target)==POISON
        held=q.commands(),list(q.buffers),q.open_attempts,bytes(q.cpu.mem_read(TRAILER,64))
        q.mode='other-owner'
        reopened=q.open_decoder()
        assert reopened and q.play(reopened,p[:2])==refs[:2]
        q.close(reopened)
        assert held==(q.commands(),list(q.buffers),q.open_attempts,bytes(q.cpu.mem_read(TRAILER,64)))
        assert q.claim_open and q.device_open
    assert q.run(q.entry,(BASE,0,0))==1 and not q.allocations and not q.loaded
    return dict(when=when,job=job,slot=prior%2,extra_submits=q.decodes-prior,retained=len(q.buffers),
                preserved=not base,sw_frame_and_reopen=not base)


def run(tag):
    if not __debug__ or tag not in ('lease89return','lease89submit','lease89arena'):
        raise ValueError('PC stream23 trial only')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    build=WORK/'astra89'/tag/'stream23/isolated-field-diagnostic-batch'
    abi=json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    assert build.resolve()==build and abi['vid1_stream23'] and not abi.get('device_build')
    p=list(packets(31,30,4))[:3]
    codec=decoder()
    refs=[planar_bytes(codec.decode(av.Packet(x))[0]) for x in p]
    rows=[]
    for phase in ('copy-start','copy-response','publish-response'):
        for job in ('third','second','retry','first'):
            row=case(build,phase,job,tag=='lease89return',p,refs)
            print(row,flush=True)
            rows.append(row)
            gc.collect()
    print(json.dumps(dict(image=sha256((build/'i30usb.dll').read_bytes()).hexdigest(),rows=rows)))


if __name__=='__main__':run(*sys.argv[1:])
