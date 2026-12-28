"""Cross-check attested synthetic credit times against encrypted virtual IN ranges."""
from statistics import median


def intervals(item):
    q, ack = item['queued'], item['ack']
    fragments = item['fragments']
    assert fragments and 0 <= item['backlog'] <= 65536
    end = fragments[0]['start']
    assert end >= item['backlog']
    prev = q
    for i, f in enumerate(fragments):
        assert f['start'] == end and f['reads'] > 0
        assert f['body'] - end == (8 if i == 0 and len(fragments)>1 else 4)
        assert f['stop'] > f['body']
        end = f['stop']
        for when in (f['first'], f['body_start'], f['final']):
            assert len(when) == 2 and all(x <= y for x,y in zip(prev, when))
            prev = when
    assert len(ack) == 2 and all(x <= y for x,y in zip(prev, ack))
    first, last = fragments[0]['first'], fragments[-1]['final']
    def row(i,scale):
        values=[q[i], first[i], last[i], ack[i]]
        return dict(zip(('queue','transfer','return','total'),
                    [round((r-l)/scale,3) for l,r in zip(values,values[1:])]+
                    [round((values[-1]-values[0])/scale,3)]))
    return dict(bytes=end-fragments[0]['start'], fragments=len(fragments), ahead=item['backlog'],
                ms=row(1,1e6), ticks=row(0,1))


def blocked(packets,channel):
    def bounds(p):
        return p['queued'][1],p['fragments'][0]['first'][1],p['fragments'][-1]['final'][1],p['ack'][1]
    windows=[bounds(p)[2:] for p in packets if p['channel']==3]
    assert windows and all(a[1]<=b[0] for a,b in zip(windows,windows[1:]))
    queued=[bounds(p)[:2] for p in packets if p['channel']==channel and not p['code']]
    waits=[sum(max(0,min(last,ack)-max(first,read)) for read,ack in windows)
           for first,last in queued]
    total=sum(b-a for a,b in queued)
    return dict(wait_ms=round(total/1e6,3),under_video_ms=round(sum(waits)/1e6,3),
                overlap_count=sum(w>0 for w in waits),
                reads_before_ack=sum(any(read<=b<ack for read,ack in windows) for a,b in queued))


def summarize(r):
    stream = r['endpoint']
    assert not stream['pending']
    packets = stream['acked']
    assert len(packets) == 121
    tx = [e for e in r['ledger'] if e[1]=='tx' and e[3] in (0,1)]
    rx = [e for e in r['ledger'] if e[1]=='rx' and e[3]==0x8004]
    order = sorted(packets,key=lambda p:p['fragments'][0]['start'])
    prev = 0
    for item, sent in zip(order,tx,strict=True):
        assert item['queued'][0] == sent[0] and sent[2:4] == [item['channel'], item['code']]
        assert item['fragments'][0]['start'] >= prev
        prev = item['fragments'][-1]['stop']
    assert prev <= stream['consumed']
    media={3:[],4:[],6:[]}
    for item, received in zip(packets,rx,strict=True):
        assert item['ack'][0]==received[0] and item['channel']==received[2]
        if not item['code']:
            media[item['channel']].append(intervals(item))
        else:
            assert item['channel']==4 and item['code']==1
            asc=intervals(item)
    assert [len(v) for v in media.values()]==[42,66,12]
    for item, obs in zip(media[3],r['ack'],strict=True):
        assert item['ticks']['total']==obs['guest_ticks']
        # Timers bracket encoding and book-keeping on top of the endpoint interval.
        assert item['ms']['total']<=obs['ack_ms']+0.002
    def stats(items):
        worst=max(range(len(items)),key=lambda i:items[i]['ms']['total'])
        return dict(count=len(items), max_index=worst+1, worst=items[worst],
                    median_ms={k:round(median(i['ms'][k] for i in items),3) for k in items[0]['ms']},
                    encrypted_bytes=sum(i['bytes'] for i in items),
                    fragments=sum(i['fragments'] for i in items))
    return dict(endpoint_bytes=stream['consumed'],video=stats(media[3]),first=media[3][0],
                second=media[3][1],music=stats(media[4]),guide=stats(media[6]),asc=asc)
