"""Recalculate music throughput and locate video stalls from numerical evidence only."""
from pathlib import Path
import json
import sys

HZ=32768


def measure(data, begin, end):
    # Samples use cumulative values, including failed USB reads. Measure only
    # a contiguous interval with no camera event and no video DATA/ACK growth.
    rows=data['samples']
    i=next(i for i,r in enumerate(rows) if r[0]==begin)
    j=next(i for i,r in enumerate(rows) if r[0]==end)
    if j<=i:
        raise ValueError('empty interval')
    samples=rows[i:j+1]
    a,b=samples[0],samples[-1]
    if any(a[1]<=tick<=b[1] for _,tick in data.get('camera',[])):
        raise ValueError('camera interval')
    if data['wire'][1] or not all(r[4:7]==a[4:7] and r[11]==a[6] for r in samples):
        raise ValueError('video progressed or host header coverage incomplete')
    if not all(y[1]>x[1] and all(u<=v for u,v in zip(x[2:],y[2:]))
               for x,y in zip(samples,samples[1:])):
        raise ValueError('counter discontinuity')
    codec=data['counts']['advertised']
    if codec==1:
        if data['counts']['music_bytes']!=8192*data['counts']['music_data']:
            raise ValueError('variable PCM sizes require a byte timeline')
        music=(b[2]-a[2])*8192/192000
    elif codec==4 and b[8]>a[8]:
        music=(b[8]-a[8])*1024/48000
    else:
        raise ValueError('requires decoded LC or fixed PCM')
    guest=(b[1]-a[1])/HZ
    return dict(host_seconds=end-begin,guest_seconds=round(guest,3),music_seconds=round(music,3),
                fraction=round(music/guest,4),read_bytes=b[13]-a[13],reads=b[14]-a[14],
                failed=b[15]-a[15],wire_music_gap=max(abs(r[12]-r[7]) for r in samples),
                video_data=a[4],video_ack=a[5])


def review(folder):
    def load(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    for name,a,b in [('null',225,346),('lc3',188,301)]:
        data=load(name)
        print(name,measure(data,a,b))
        clear,=[k for label,k in data['camera'] if label=='clear']
        stats=data['counts']
        ticks=[stats[key] for key in ('last_video_stop_tick','last_video_start_tick',
                                      'first_data_after_stop_tick')]
        assert ticks==sorted(ticks) and clear<ticks[0]
        print('guest s after clear, STOP / START / DATA', [round((t-clear)/HZ,3) for t in ticks])
    join=load('join')
    stats=join['counts']
    assert stats['lc_rejoin']==stats['peer_pong']==stats['video_stop']==5
    assert stats['music_start']==stats['music_config']==1
    assert stats['lc_frames']==stats['adts_frames']==stats['music_ack_sent']-1
    assert 'lc_error' not in stats and stats['lc_open']==6
    clears=[tick for label,tick in join['camera'] if label=='clear']
    resumes=[event[1] for event in join['selected_events'] if event[2]==13]
    assert len(clears)==5
    for i,(clear,video,reopen,snapshot) in enumerate(zip(
            clears,join['video_returns'],resumes,join['at_rear'],strict=True)):
        stop,start,new=video
        assert snapshot[0]<stop<start<new<reopen and clear<new
        end=join['at_rear'][i+1][0] if i+1<len(clears) else join['samples'][-1][1]
        assert any(clear<e[1]<reopen and e[2]==7 and e[4]==3 for e in join['selected_events'])
        assert any(reopen<r[1]<end and r[8]>snapshot[3] and r[9]>snapshot[4]
                   for r in join['samples'])
        print('manual cycle',i+1,'clear to new DATA',round((new-clear)/HZ,3))
    for name,codec in [('arm-raw',2),('arm-adts',4)]:
        data=load(name)
        c=data['counts']
        assert c['advertised']==c['music_requested_codec']==codec
        assert all(c[k]==1 for k in ('music_setup','music_start','aac_asc','peer_goodbye_reply'))
        frames,size,low,high=data['observed_au_n_sum_min_max']
        assert frames==c['music_ack_sent']-1 and low*frames<=size<=high*frames
        print(name,'nominal kbps',size*8*48/(frames*1024))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('pass the oasis50 evidence directory with assertions enabled')
    review(Path(sys.argv[1]))
