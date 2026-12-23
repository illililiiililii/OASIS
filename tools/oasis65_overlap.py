"""Offline PC marker pairing. Never read TLS data or phone identifiers."""
from statistics import median
from oasis64_stages import ROW, MAX_ROWS, streaming, wait_budget, analyze


def publication(rows):
    """A failing session can still identify an individual delayed PCM publication.
    Don't infer stream throughput from a decoded prefix or an abandoned queue.
    """
    completed = []
    pending = []
    for i,row in enumerate(rows):
        if row[3]!=4: continue
        if row[2] in (74,78,79):
            pending.append(i)
        if row[2]==11:
            if [rows[k][2] for k in pending]!=[74,78,79]:
                raise ValueError('ambiguous worker epoch')
            first,start,stop=pending
            if not (rows[first][4]==rows[start][4]==rows[stop][4] and rows[stop][5]==row[4]==4096):
                raise ValueError('unconfirmed PCM slot')
            segment=rows[first:i]
            completed.append(dict(
                seq=rows[first][6], slot=rows[first][4],
                elapsed_ms=row[5], worker_ms=round((rows[stop][1]-rows[start][1])/32.768,3),
                until_publish_ms=round((row[1]-rows[stop][1])/32.768,3),
                video_chunks=sum(r[2:4]==(68,3) for r in segment),
                video_boundary=sum(r[2:4]==(83,3) for r in segment),
                bulk_in=sum(r[2:4]==(64,1) for r in segment),
                backend_returns_during_step=sum(r[2:4]==(76,1) for r in rows[start:stop])))
            pending=[]
    if pending or not completed: raise ValueError('incomplete job trace')
    return dict(jobs=len(completed),worst=max(completed,key=lambda x:x['elapsed_ms']),
                held_across_video=sum(r['video_chunks']>0 for r in completed),
                backend_overlap_jobs=sum(r['backend_returns_during_step']>0 for r in completed))


def credits65(rows):
    """Reconstruct an uninterrupted single START. Don't normalize a failing tail."""
    if len(rows)>=MAX_ROWS: raise ValueError("full capture")
    starts=config=codec=seen=peak=head=acked=stopped=0
    reserved=None
    pending=[]
    full=None
    last=0
    for r in rows:
        if r[3]!=4: continue
        if r[0]<last: raise ValueError("non-monotone capture")
        last=r[0]
        kind,code=r[2],r[4]
        if (kind,code)==(1,0x8001):
            starts+=1
            if starts!=1 or codec or seen: raise ValueError("multiple music epochs")
        elif (kind,code)==(1,1):
            if starts!=1 or codec or seen: raise ValueError("ambiguous codec")
            codec=1
        elif (kind,code)==(1,0):
            if not config or stopped: raise ValueError("outside streaming")
            seen+=1
        elif kind==74:
            if not seen or reserved or stopped or len(pending)>=8 or code!=(head+len(pending))%8:
                raise ValueError("slot ownership")
            if r[6]!=seen or seen!=acked+len(pending)+1: raise ValueError("packet gap")
            reserved=(seen,code)
        elif kind==11:
            if code!=4096 or reserved is None or stopped: raise ValueError("bad publication")
            pending.append(reserved)
            if len(pending)==8 and full is None: full=reserved[0]
            reserved=None
            peak=max(peak,len(pending))
        elif (kind,code)==(2,0x8004):
            if not config:
                if not codec or seen: raise ValueError("missing codec")
                config=1
                continue
            if stopped or not pending or pending[0]!=(acked+1,head):
                raise ValueError("unearned credit")
            pending.pop(0)
            acked+=1
            head=(head+1)%8 if pending else 0
        elif (kind,code)==(1,0x8002):
            if not config or stopped or reserved: raise ValueError("ambiguous STOP")
            stopped=1
    if not seen or reserved or not config: raise ValueError("incomplete run")
    return dict(data=seen,ack_without_config=acked,peak=peak,first_result_at_full=full,
                unpaired=pending,unpublished=seen-acked-len(pending),stop=bool(stopped))


def measure(rows):
    if not rows or len(rows) >= MAX_ROWS or any(a[0]>b[0] or a[1]>b[1] for a,b in zip(rows,rows[1:])):
        raise ValueError('invalid or full capture')
    def elapsed(pairs):
        return [len(pairs)] + ([round(median((b[i]-a[i])*factor for a,b in pairs),3)
                                for i,factor in ((0,1e-6),(1,1000/32768))] if pairs else [])

    def spans(left,right):
        start = None
        for row in rows:
            if row[2:4] == left:
                # BearSSL header and record body both emit 68. Measure only
                # the last receive span up to plaintext publication.
                if start is not None and left[0] != 68:
                    raise ValueError('overlapping single-owner requests')
                start = row
            elif row[2:4] == right:
                if start is None:
                    raise ValueError('unmatched return')
                yield start,row
                start = None
        if start is not None:
            raise ValueError('missing return')

    jobs = list(spans((78,4),(79,4)))
    packets = [row for row in rows if row[2:5]==(1,4,0)]
    video = [row for row in rows if row[2:5]==(1,3,0)]
    ack = [row for row in rows if row[2:5]==(2,4,0x8004)]
    pcm=[r for r in rows if r[2:4]==(11,4)]
    if len(pcm)!=len(jobs) or any(r[4]!=4096 for r in pcm):
        raise ValueError('missing decoded output')
    if not jobs or len(jobs)!=len(packets) or any(a[4]!=b[4] or b[5]!=4096 for a,b in jobs):
        raise ValueError('incomplete AAC run')
    samples = [r for r in rows if packets[0][0] <= r[0] < packets[-1][0]]
    if not samples: raise ValueError('no continuous sample')
    def overlap(items):
        idx=hits=0
        for a,b in jobs:
            while idx<len(items) and items[idx][1][0] <= a[0]:
                idx+=1
            if idx<len(items) and items[idx][0][0]<b[0]:
                hits+=1
        return hits
    def output(channel):
        return [(a,b) for a,b in spans((64,channel),(65,channel))
                if packets[0][0]<=a[0]<packets[-1][0]]
    joins=[r[4:] for r in rows if r[2]==80]
    release=[r[4:] for r in rows if r[2:4]==(81,2)]
    ingress=[r[4:6] for r in rows if r[2:4]==(81,1)]
    if ingress and ingress != [(0,0)]: raise ValueError('IN release not proven')
    if len(joins)!=1 or joins[0][:2]!=(0,0) or len(release)!=1 or release[0][:2]!=(0,0):
        raise ValueError('missing clean join or event release')
    if len(ack)!=len(packets)+1 or any(not (p[0]<=a[0]<b[0]<=r[0]<=k[0]) for p,(a,b),r,k in zip(packets,jobs,pcm,ack[1:])):
        raise ValueError('unexpected ACK order')
    budget = {}
    metrics = analyze(rows,budget=budget)
    worst = max(pcm,key=lambda r:r[5])
    return dict(publication=publication(rows),aac_barrier_max_ms=worst[5],video_boundary_count=sum(r[2]==83 for r in rows),
                scalar=metrics, uniform=budget, stream=streaming(rows), music_ack_including_config=len(ack),
                in_close=ingress, joins=[x[:2] for x in joins], event_close=[x[:2] for x in release],
                worker_step=elapsed(jobs), data_intervals=elapsed(list(zip(packets,packets[1:]))),
                longest_video_data_ms=max([round((b[0]-a[0])/1e6,3) for a,b in zip(video,video[1:])],default=None),
                worker_in=overlap(list(spans((64,1),(65,1)))),
                worker_backend_returns=overlap([(x,x) for x in rows if x[2:4]==(76,1)]),
                worker_video_data=overlap([(x,x) for x in video]), worker_tls=overlap(list(spans((68,4),(69,4)))),
                worker_video_tls=overlap(list(spans((68,3),(69,3)))),
                usb_out=elapsed(output(2)), waits=wait_budget([samples]))


if __name__=='__main__':
    import json,sys
    from pathlib import Path
    path=Path(sys.argv[1])
    if path.stat().st_size >= ROW.size*MAX_ROWS: raise ValueError('full capture')
    report={():measure,('--publication-only',):publication,('--credits',):credits65}[tuple(sys.argv[2:])]
    print(json.dumps(report(list(ROW.iter_unpack(path.read_bytes()))),indent=2))
