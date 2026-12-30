"""Exact one-credit mixed-size .061 signal audit, independent of the 20 ms gate."""
import sys,json
from check123_blocks import ROOT,ROW,audit
from check136_profiles import PREFIX
from check142_panel import pcm_spans
from check150_burst import SIZES


def inspect(n,variant="Burst"):
    if variant not in ("Burst","Last","Bound","Wide","Slice","Front","Lead"):raise ValueError(variant)
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('completed numbered CE trial only')
    folder=ROOT/(PREFIX+variant+n)
    report=audit(n,waiting=True,present109=True,worker='Worker',guidance117=True,
                 refill120=True,deep121=True,commit123=True,prime125=True,scan127=True,
                 serial128=True,queue132=True,extra=variant)
    return ordered(n,variant,folder,report)


def ordered(n,variant,folder,report):
    panel=variant=='View'
    sizes=SIZES if variant in ("Burst","Front","Lead") else SIZES[::-1]
    data=json.loads((folder/'closed89.json').read_bytes())
    assert data['variant136']==variant and report['video']==(42 if panel else 30)
    ref=json.loads((ROOT/(PREFIX+('TenPanel1' if panel else 'Ten1'))/'closed89.json').read_bytes())
    for group,field in [('ack','h264_sha256'),('surfaces','sha256')]:
        assert [d[field] for d in data[group]]==[d[field] for d in ref[group]]
    expected=ref['renderer']
    if variant in ('Slice','Lead','View'):
        # The new executable is exactly one cluster larger than Ten1.
        # Require the entire earlier measured 525-cluster map, including
        # untouched media, and keep Ten1 for every display and AU hash.
        from hashlib import sha256
        from check100_matrix import DOC
        raw=(DOC/'timing144-fair.json').read_bytes().replace(b'\\r\\n',b'\\n')
        assert sha256(raw).hexdigest()=='3e5ede53fa0e9c1ff5fa020c1718fafaa31181c18f2e91f149fbf3474d227629'
        layout=json.loads(raw)['layout']
        assert layout['media']==expected['lease141']['media']
        assert layout['usb']==[[242585,505],[1517,20]]
        expected=dict(expected,lease141=layout)
    assert len(data['surfaces'])==(42 if panel else 30) and data['renderer']==expected
    assert data['guidance117']==[[1,44100,2,16]] and data['pending_at_exit']==0
    trace=(folder/'test.serial.log').read_bytes()
    for mark in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
        assert trace.count(mark)==1
    end,=[m[0] for m in data['ledger'] if m[1:]==['rx',0,16,'']]
    assert 0<=data['end']-end<2_001_307
    packets=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('tx',6,0)]
    credits=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('rx',6,0x8004)]
    stop,=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('tx',6,0x8002)]
    assert len(packets)==len(credits)==len(SIZES)==12 and stop==credits[-1]
    assert all(a<=t for a,t in zip(credits,packets[1:]))
    log=[(t,op,a,b) for _,t,op,ch,a,b,_,_ in
         ROW.iter_unpack((folder/'stages64.bin').read_bytes()) if ch==4 and op in (72,73)]
    accepted=[]
    for (t,op,a,b),(u,p,r,s) in zip(log[::2],log[1::2],strict=True):
        assert packets[0]<=t<=u and (op,p,a,b,s)==(72,73,0,3840,3840)
        if not r:accepted.append(u)
    assert accepted==sorted(accepted)
    def ms(t):return round(t*1000/32768,3)
    # Full blocks already handed off at each credit. Partial input can stay
    # with the mixer, so also check the final two complete 640-byte packets.
    cumulative=0
    rows=[]
    for size,t,a in zip(sizes,packets,credits,strict=True):
        cumulative+=size
        before=sum(u<=a for u in accepted)
        assert before*640<=cumulative
        rows.append(dict(bytes=size,ack_ms=ms(a-t),writes=before,
                         remaining_bytes=cumulative-before*640))
    spans=pcm_spans(folder,report)
    samples={k:dict(frames=count,span_ms=report[k]['span_ms'],
                    internal_zero_ms=report[k]['internal_zero_ms'],
                    hash=report[k]['sha256']) for k,count in spans.items()}
    expected=sum(SIZES)//32
    video=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('rx',3,0x8004)]
    return dict(physical=False,synthetic=True,automatic_resume=False,variant=variant,trial=int(n),
        expected_ms=expected,guide=rows,accepted=len(accepted),refused=len(log)//2-len(accepted),
        at_stop=sum(t<=stop for t in accepted),reset_discard=data['capture']['reset_discard_bytes'],
        pending=data['pending_at_exit'],samples=samples,
        continuous=all(not report[k]['internal_zero_frames'] and
            abs(1000*count-expected*report[k]['rate'])<=1000 for k,count in spans.items()),
        matched_lcd=len(video),max_gap_ms=ms(max(b-a for a,b in zip(video,video[1:]))),
        concurrent=report['video_during_prompt_and_tail'],goodbye_ms=ms(data['end']-end))


def passed(d):
    # A legitimate partial block may not conceal another complete block.
    # Do not accept vacuous success from a truncated or reordered report.
    sizes=tuple(r['bytes'] for r in d['guide'])
    if sizes not in (tuple(SIZES),tuple(SIZES[::-1])):
        return False
    cumulative=0
    for r in d['guide']:
        cumulative+=r['bytes']
        if (r['writes'],r['remaining_bytes'])!=divmod(cumulative,640):
            return False
    return (d['accepted']==d['at_stop']==34 and d['refused']==d['reset_discard']==d['pending']==0
            and d['continuous'] and d['matched_lcd']==(42 if d.get('variant')=='View' else 30) and d['concurrent']>0)


if __name__=='__main__':
    result=inspect(*sys.argv[1:])
    print(json.dumps(dict(result,passed=passed(result)),indent=2))
