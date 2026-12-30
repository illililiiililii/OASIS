"""Before/after USB playback and map return with the same closed PC63 workload."""
import json
import sys

from check112_audit import ROOT,TAGS,audit


def compare(n):
    if not __debug__ or not n.startswith('170') or not n.isascii() or not n.isdecimal():
        raise ValueError('private numbered trials only')
    rows=[]
    for number in ('1662',n):
        folder=ROOT/(TAGS[63]+number)
        session=json.loads((folder/'closed89.json').read_bytes())
        report=audit(number)
        if number=='1662':
            saved=json.loads((folder/'preferences166.json').read_bytes())['second']
            old=session
        else:
            saved=json.loads((folder/'route170.json').read_bytes())
        assert saved==json.loads(json.dumps(report))
        for series,key in [('surfaces','sha256'),('ack','h264_sha256')]:
            assert [a[key] for a in session[series]]==[a[key] for a in old[series]]
        assert session['pilot']==old['pilot']
        events=[e['name'] for e in session['navi']['events']]
        assert events==[e['name'] for e in old['navi']['events']]
        capture=session['capture']
        assert not any(capture.get(key,0) for key in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
        video=[t for t,d,ch,op,_ in session['ledger'] if (d,ch,op)==('rx',3,0x8004)]
        assert len(video)==42 and all(a<b for a,b in zip(video,video[1:]))
        def gap(ticks):
            return round(max(y-x for x,y in zip(ticks,ticks[1:]))*1000/32768,3)
        rows.append(dict(trial=number,views=report['visits'],frames=report['frames'],
                         aac=report['aac'],guide=report['guide'],missing=report['missing_after'],
                         first30_max_ms=gap(video[:30]),touch_pause_ms=gap(video[29:31]),
                         final12_max_ms=gap(video[30:]),signal=report['signal'],
                         reset_discard_bytes=capture['reset_discard_bytes'],
                         queued_bytes=capture['queued_bytes'],dropped_frames=capture['dropped_source_frames']))
    return dict(physical=False,synthetic=True,same_video=True,same_lcd=True,same_events=True,
                same_pilots=True,rows=rows)


if __name__=='__main__':
    n,=sys.argv[1:]
    print(json.dumps(compare(n),indent=2))
