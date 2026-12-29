"""Attribute terminal PCM loss without treating a failed chain as a pass."""
from hashlib import sha256
import json
from statistics import median
import sys

from check89_attenuation import check as attenuation
from check89_chain import verify as chain
from check89_closed import audit, credits
from check89_pilot import clips
from check89_credit import report as credit
from check89_rounds import check as rounds
from check92_packets import confirm, original
from check92_report import ROOT, OUT, read
from check92_uy import reference


def controller(d,folder):
    pcm=(folder/'pilot44100.pcm').read_bytes()
    signal=(folder/'bus44100.pcm').read_bytes()
    assert d['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    assert d['bus']['sha256']==sha256(signal).hexdigest()
    slots=[(e[0],e[4]) for e in d['bus']['events'] if e[1] is not None]
    assert len(slots)*8320==len(signal)
    assert d['saf']['pending']==0
    edges=d['saf']['edges']
    owner,={e[2] for e in edges+d['saf']['transitions']}
    assert all(e[6:9]==[65536,65536,0] and e[13]==32768 for e in edges)
    base=min(e[3] for e in edges)
    offset=delivered=0
    omitted=[]
    for start,end in zip(edges[::2],edges[1::2],strict=True):
        assert (start[1],end[1])==(1,0) and start[0]<=end[0]
        n,src,peak,m,dst,after=end[14:]
        assert end[4]-start[4]==n and end[3]-start[3]==m and m%4==0
        assert sha256(pcm[offset:offset+n]).hexdigest()==src
        lane,within=divmod(start[3]-base,8320)
        assert lane in (0,1) and within+m<=8320
        slot=next((i for i,(t,side) in enumerate(slots) if side==2080*lane and t>=end[0]),None)
        if slot is None:
            omitted.append(dict(end=end[0],frames=m//4,peak_in=peak,peak_out=after))
        else:
            pos=slot*8320+within
            assert not omitted and sha256(signal[pos:pos+m]).hexdigest()==dst
            delivered+=1
        offset+=n
    assert offset<=len(pcm) and (len(pcm)-offset)%4==0
    n=sum(item['frames'] for item in omitted if item['peak_out'])
    return dict(matched_calls=delivered,unread=omitted,frames_in_unread_signal_calls=n,
                duration_ms=round(n*1000/44100,3),final_slot=slots[-1][0],last_mix=edges[-1][0]),pcm[offset:]


def account(d,folder):
    result,left=controller(d,folder)
    assert not left
    return result


def truncated_input(d,folder):
    # Negative control only. Never extend the ordinary per-call proof to
    # accept a mismatch between driver writes and the mixer input.
    from array import array
    assert folder.name=='mtls89p92videoPendingDirectPair1'
    result,left=controller(d,folder)
    assert len(left)==5504 and sum(bool(b) for b in left)==851
    data=array('h',left)
    assert sys.byteorder=='little'
    result['missing_at_mixer']=dict(frames=len(left)//4,peak=max(map(abs,data)),
        nonzero_frames=sum(bool(a or b) for a,b in zip(data[::2],data[1::2],strict=True)),
        sha256=sha256(left).hexdigest())
    return result


def overlap(d):
    ledger=credits(d['ledger'],{s:list(map(len,clips(s))) for s in (36,37)})
    stamps=[t for t,a,c,op,_ in d['ledger'] if a=='tx' and c==3 and not op]
    assert len(stamps)==42
    return {str(s):sum(ledger[s]['first']<=t<=ledger[s]['last'] for t in stamps)
            for s in (36,37,45)}


def rejected():
    tag='mtls89p92videoPendingDrain2'
    root=ROOT/tag
    d=read(root/'closed89.json')
    assert d['kind']=='drain92' and d['goodbye'] and d['exit_seen']
    confirm(original(tag))
    counts=overlap(d)
    assert counts=={'36':39,'37':0,'45':17} and 'resume_input92' not in d
    try:
        audit(tag)
    except AssertionError:
        pass
    else:
        raise ValueError('missing overlap accepted')
    return dict(tag=tag,source=sha256((root/'closed89.json').read_bytes()).hexdigest(),
                passed=False,reason='no video TX in second music window',video_tx=counts,
                **account(d,root))


def examine(name,expected):
    tag='mtls89p92videoPending'+name
    if not __debug__ or not name.isalnum() or not name.startswith(('Sync','Direct','Drain')):
        raise ValueError('isolated synchronous A/V test only')
    folder=ROOT/tag
    d=read(folder/'closed89.json')
    base=read(ROOT/'mtls89p901'/'closed89.json')
    checks=audit(tag)
    confirm(original(tag))
    assert d['pilot']==base['pilot'] and d['audio_sent']==66 and d['guide']==12
    assert d['video']==d['frames']==len(d['surfaces'])==len(d['ack'])==42
    for key,item in (('ack','h264_sha256'),('surfaces','sha256')):
        assert [r[item] for r in d[key]]==[r[item] for r in base[key]]
    assert all(s['ok'] for s in d['surfaces'])
    clock=read(folder/'clock89.json')
    assert clock['discovery'] and not clock['terminal_time_error']
    def proof(key):
        return read(OUT/f'{tag}-{key}.json')
    bus=proof('bus')
    assert bus['flow']['trace']==checks['digest'] and bus['bus_sha256']==d['bus']['sha256']
    assert proof('rounds')==rounds(tag) and proof('spans')==credit(tag)
    gain=proof('gain')
    assert gain==attenuation(tag)
    h=d['host92']
    assert h['sessions']==1 and h['frames']==42 and h['i420']==expected['i420']
    log=(folder/'test.serial.log').read_bytes()
    assert b'one-slot GDI video worker started' not in log
    assert b'DirectDraw UYVY output presented.' in log and b'FF10: closed' in log
    if not name.startswith('Sync'):
        assert h['uyvy']==expected['uyvy'] and h['converted']==42 and not h['arm_fallback']
    counts=overlap(d)
    if 'Pair' in name:
        assert d['resume_input92']==dict(first=32,second=10)
        assert counts['37']>=10 and counts['36']>0 and counts['45']>0
    else:
        assert 'resume_input92' not in d
    tail=truncated_input(d,folder) if name=='DirectPair1' else account(d,folder)
    missing=tail['frames_in_unread_signal_calls'] or 'missing_at_mixer' in tail
    try:
        result=chain(tag)
    except AssertionError:
        assert missing and not (OUT/f'{tag}-chain.json').exists()
    else:
        assert not missing and proof('chain')==result
    last=d['ledger'][-4:]
    assert [r[1:4] for r in last]==[['tx',4,0],['rx',4,32772],['tx',4,32770],['rx',0,16]]
    times=dict(zip(('last_tx','credit','stop','goodbye_reply'),(r[0] for r in last),strict=True))
    times.update(reset=d['wave'][-2][0],close=d['wave'][-1][0])
    assert list(times.values())==sorted(times.values())
    latency=[p['ack_ms'] for p in d['ack']]
    return dict(tag=tag,kind=d['kind'],source=checks['digest'],chain_passed=not missing,video_tx=counts,
                identical_video=42,music=66,guidance=12,elapsed_s=round(d['elapsed'],3),
                cpu_s=round(d['cpu_ns']/1e9,3),ack_median=round(median(latency),3),ack_max=max(latency),
                aac_speed=proof('rounds')['windows']['all']['guest_wall_ratio'],
                landmarks={k:bus[k]['found'] for k in ('driver','bus')},missing=bus['bus']['missing'],
                gain_restarts=[v['block'] for v in gain['shift11']],ticks=times,**tail)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    expected=reference()
    runs=[examine(s,expected) for s in ['Sync1','Direct1',*sys.argv[1:]]]
    assert [s['frames_in_unread_signal_calls'] for s in runs[:2]]==[2432,352]
    print(json.dumps(dict(hz=32768,expected=expected,rejected=rejected(),runs=runs),indent=2,allow_nan=False))
