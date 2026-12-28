"""Compare AAC timing only after the original per-run media and LCD gates."""
from hashlib import sha256
import json,sys
from check89_extent import OUT,ROOT


def read(n):
    name=f'mtls89p{n}'
    root=ROOT/name
    assert root.resolve()==root
    def load(suffix):return json.loads((OUT/(name+'-'+suffix+'.json')).read_bytes())
    raw=(root/'closed89.json').read_bytes()
    c=json.loads(raw)
    bus=load('bus')
    chain=load('chain')
    stats=load('rounds')
    phases=load('spans')
    gain=load('gain')
    assert all(v['tag']==name for v in (bus,chain,stats,phases,gain))
    assert bus['flow']['trace']==stats['source']==sha256(raw).hexdigest()
    assert phases['stages']==sha256((root/'stages64.bin').read_bytes()).hexdigest()==c['stage_sha']
    assert bus['bus_sha256']==sha256((root/'bus44100.pcm').read_bytes()).hexdigest()
    assert c['kind']==('yield' if n>=16 else 'retire')
    assert (n in (13,15,17))==bool(c.get('idle_requests'))
    assert all(c[k] for k in ('tls','asc','media','restart','goodbye','exit_seen'))
    assert c['stop']=='guest_stopped' and (c['video'],c['audio_sent'],c['guide'])==(42,66,12)
    assert len(c['ack'])==len(c['surfaces'])==42
    assert all(s['n']==k+1 and s['ok'] for k,s in enumerate(c['surfaces']))
    assert chain['input_calls']==chain['output_calls'] and not chain['unsent_silent_frames']
    r=stats['windows']['all']
    p=phases['windows']['all']
    assert r['n']==64 and sum(x['total'] for x in p.values())==r['ticks']['after_in']
    hits=bus['bus']
    assert hits['found']==204 and hits['missing']==[0,35] and hits['out_of_order']==0
    samples=hits['positions']
    # First landmark in each 20 ms block. Keep STOP / START separate.
    def interval(i,j):return round((samples[j][0]-samples[i][0])/44.1,3)
    report=dict(tag=name,kind=c['kind'],source=stats['source'],video=bus['flow']['stream'],
                pilot=c['pilot'],host_guest=r['guest_wall_ratio'],music_guest=r['media_guest_ratio'],
                music_ticks=r['ticks']['total'],after_in=r['ticks']['after_in'],
                video_ticks=bus['flow']['video']['ticks']['sum'],
                spans={k:v['total'] for k,v in p.items()},calls=chain['input_calls'],
                quiet_blocks=[i['block'] for i in gain['shift11']],empty=chain['full_to_empty'],
                gap_ms=max(interval(i,i+1) for i in (*range(1,34),*range(36,69))),
                restart_ms=interval(34,36))
    if n in (14,15):
        wake=load('wake')
        assert wake['hash']==c['stage_sha'] and wake['tag']==name
        values=wake['total_64']
        assert values['wake']==p['worker_wake']['total']
        report['wakeup']=values
    return report


if __name__=='__main__':
    mode,=sys.argv[1:]
    if not __debug__ or mode not in ('edges','yield'):raise ValueError('named trials only')
    rows=[read(i) for i in range(12,16 if mode=='edges' else 18)]
    assert all((x['pilot'],x['video'])==(rows[0]['pilot'],rows[0]['video']) for x in rows)
    data=(json.dumps(dict(physical=False,tick_hz=32768,rows=rows),indent=2)+'\n').encode()
    file=OUT/('response89-'+mode+'.json')
    if file.exists():assert file.read_bytes()==data
    else:
        with file.open('xb') as f:f.write(data)
    for x in rows:print(x['tag'],x['after_in'],x['music_guest'],x['gap_ms'],x['restart_ms'])
