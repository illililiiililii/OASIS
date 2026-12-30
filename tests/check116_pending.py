"""Pair a real CE video worker with bounded idle IN and manual presentation."""
from unittest.mock import patch
import json
import sys
from check109_present import Drain109,TAG,TRACE,ROOT,renderer,main
from check105_compare import grade,audit


def run(n,*,packed=False):
    tag=TAG+('WaitPresentPacked' if packed else 'WaitPresentWorker')+n
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh numbered PC trial required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(tag,'retire','stages',guest=Drain109,home=True,renderer=56)


def compare(n,*,packed=False):
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered private CE evidence required')
    result=dict(physical=False,synthetic=True)
    if packed:
        result.update(reference_worker='Worker',candidate_worker='Packed')
    for key,worker,i in [('reference','Worker' if packed else False,'1'),
                         ('candidate','Packed' if packed else 'Worker',n)]:
        report=audit(i,waiting=True,present109=True,worker=worker)
        folder=ROOT/(TAG+'WaitPresent'+(worker or '')+i)
        data=json.loads((folder/'closed89.json').read_bytes())
        trace=(folder/'test.serial.log').read_bytes()
        for marker in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
            assert trace.count(marker)==1
        end,=[m[0] for m in data['ledger'] if m[1:]==['rx',0,16,'']]
        assert 0<=data['end']-end<2_001_307
        result[key]=dict(**grade(data,report),idle_reads=data['idle_requests'],
                         failed_reads=trace.count(b'ReadDMA failed'),pending=data['pending_at_exit'],
                         goodbye_ms=round((data['end']-end)*1000/32768,3))
        if key=='reference':
            reference=data
            old=report
            continue
        for field in ('video_au_digest','channels','guide','video','goodbye','clock_hz'):
            assert old[field]==report[field]
        for name in ('surfaces','ack'):
            field='sha256' if name=='surfaces' else 'h264_sha256'
            assert [s[field] for s in data[name]]==[s[field] for s in reference[name]]
        assert [s['image'] for s in data['navi']['events']]==[s['image'] for s in reference['navi']['events']]
        result['signal']=report
    return result


if __name__=='__main__':
    action,n=sys.argv[1:]
    if action in ('run','packed119'):
        run(n,packed=action=='packed119')
    elif action in ('compare','compare119'):
        print(json.dumps(compare(n,packed=action=='compare119'),indent=2))
    else:
        raise ValueError('require run or compare')
