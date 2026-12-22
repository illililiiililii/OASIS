"""Recompute OASIS 51 steady AAC windows without traces or connected hardware."""
import json
from pathlib import Path
import sys

HZ=32768
WINDOW=320
AUDIO=WINDOW*1024/48000


def measure(row):
    spans=row['spans']
    growth=row['growth']
    for key in ('music_data','music_ack_sent','lc_frames'):
        if growth[key]!=WINDOW:
            raise ValueError('partial interval or unseen ACK')
    if growth['video_data'] or growth['video_ack_sent']:
        raise ValueError('not a music-only window')
    if sum(row['packets'].values())!=spans['bridge'][0]:
        raise ValueError('incomplete packet measurement')
    if not (spans['tls_rx'][0]==2*WINDOW and spans['tls_tx'][0]==WINDOW and
            spans['header'][0]==WINDOW and spans['body'][0]==2*WINDOW and
            spans['submit_out'][0]==spans['wait_out'][0]==WINDOW):
        raise ValueError('extra traffic or missing hooks')
    def ms(*keys):
        return round(1000*sum(spans[k][1][0] for k in keys)/HZ/WINDOW,3)
    guest=spans['window'][1][0]/HZ
    wall=spans['window'][2][0]/1e6
    return dict(ready=row.get('ready',False),guest_s=round(guest,4),wall_s=round(wall,4),
                guest_pct=round(100*AUDIO/guest,2),wall_pct=round(100*AUDIO/wall,2),
                bytes_in=sum(int(k)*n for k,n in row['packets'].items()),
                in_ms=ms('header','body'),out_ms=ms('submit_out','wait_out'),
                bridge_ms=ms('bridge'),tls_ms=ms('tls_rx','tls_tx'),
                aac_ms=round(growth['lc_ms']/WINDOW,3),
                sleep_ms=ms('sleep') if 'sleep' in spans else None)


def lifecycle(data,recovered=False):
    events=data['events']
    counts=data['counts']
    assert counts['lc_unload']==counts['peer_goodbye_reply']==1
    assert not (counts['lc_residual'] or counts['lc_error'])
    assert counts['lc_congestion_loss']==int(recovered)
    if recovered:
        indices=[next(i for i,row in enumerate(events) if row[2:5]==tag)
                 for tag in ([14,4,1],[7,1,3],[1,0,12],[13,4,1])]
        assert indices==sorted(indices)
        assert counts['lc_rejoin']==counts['peer_pong']==1 and counts['lc_frames']==507
        assert counts['video_data']==counts['video_ack_sent']==60
        print('recovered after queue loss at AU',events[indices[0]][9])
    assert counts['music_start']==counts['music_config']==1
    assert counts['music_data']>=counts['lc_frames']>0
    assert all(a[0]<=b[0] and a[1]<=b[1] for a,b in zip(events,events[1:]))
    def after(tick,kind,ch,code):
        return next(e for e in events if e[1]>tick and e[2:5]==[kind,ch,code])
    for (n,rear),(m,clear) in zip(data['rear'],data['clear'],strict=True):
        stop=after(rear,1,3,32770)
        start=after(stop[1],1,3,32769)
        frame=after(start[1],1,3,0)
        assert n==m and rear<clear<frame[1]
        print('camera',n,'clear to new DATA guest s',round((frame[1]-clear)/HZ,4))
    for e in events:
        if e[2:5]==[2,3,32772]:
            frame=after(e[1],1,3,0)
            print('video ACK to DATA',e[8],frame[8],'host ms',frame[0]-e[0],
                  'guest s',round((frame[1]-e[1])/HZ,4),'intervening AU',frame[9]-e[9])
    exit_request=after(0,1,3,32775)
    stop=after(exit_request[1],1,3,32770)
    goodbye=after(stop[1],2,0,15)
    reply=after(goodbye[1],1,0,16)
    print('last STOP to GOODBYE guest s',round((goodbye[1]-stop[1])/HZ,4),
          'reply host ms',reply[0]-goodbye[0])


def isolated(data):
    e=data['events']
    counts=data['counts']
    assert not data['rear'] and not counts['isolated_loss']
    assert counts['lc_congestion_loss']==1 and counts['peer_goodbye_reply']==1
    hit=next(row for row in e if row[2]==14)
    loss=next(row for row in e if row[1]>hit[1] and row[2:6]==[2,0,19,3])
    video=next(row for row in e if row[1]>loss[1] and row[2:5]==[1,3,0])
    assert hit[8:]==[11,9] and video[8]==12 and video[6]>loss[6]
    assert not any(row[2:5]==[2,3,32776] or row[2]==7
                   for row in e if hit[1]<row[1]<video[1])
    print('unplanned loss to video DATA, host ms',video[0]-loss[0])


if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis51/windows.json'
    for label,rows in json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else path).read_bytes()).items():
        for row in rows:
            print(label,measure(row))
    if len(sys.argv)==1:
        lifecycle(json.loads(path.with_name('cadence.json').read_bytes()))
        isolated(json.loads(path.with_name('yield51.json').read_bytes()))
        lifecycle(json.loads(path.with_name('recover51.json').read_bytes()),True)
