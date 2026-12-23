"""Passive, bounded counters on the already completed host USB calls."""
from collections import Counter
from time import monotonic_ns


def follow(phone, rx, tx, clock=monotonic_ns):
    counters=Counter()
    invoke=phone.backend.invoke
    last_in=last_video=last_out=None
    prior_audio=prior_reads=0
    # Partition a video inter-fragment interval at each *attempt*, including
    # timeouts. Time outside host IN includes OUT calls and all guest work.
    prior_open=prior_tx=prior_tail=prior_header=0
    last_attempt=None
    previous='other'
    window=Counter()

    def attempt(start,end,failed):
        nonlocal last_attempt
        if last_attempt is not None:
            between=start-last_attempt
            window['outside_ns']+=between
            window[previous+'_ns']+=between
            window[previous+'_count']+=1
            window['longest_ns']=max(window['longest_ns'],between)
        last_attempt=end
        window['failed_ns' if failed else 'in_ns']+=end-start
        window['failures']+=int(failed)

    def sample(fn,*args,**kwargs):
        nonlocal last_in,last_video,last_out,prior_audio,prior_reads,prior_open,prior_tx,prior_tail
        nonlocal previous,prior_header
        name=getattr(fn,'__name__','')
        if name not in ('read','write'):
            return invoke(fn,*args,**kwargs)
        before=rx.fragments[3],tx.counts[3],rx.counts[4]
        start=clock()
        try:
            result=invoke(fn,*args,**kwargs)
        except Exception:
            if name=='read':
                attempt(start,clock(),True)
                previous='retry'
            counters[name+'_exception']+=1
            raise
        now=clock()
        if name=='read':
            attempt(start,now,False)
            # This classifies only the previous packet boundary, not CPU time
            # in any one function. No payload bytes are saved.
            previous=('after_music' if rx.counts[4]>before[2] else
                      'within_music' if rx.left and rx.ch==4 else 'other')
            if last_in is not None:
                idle=(start-last_in)//1000
                counters['in_issue_us']+=idle
                counters['max_issue_us']=max(counters['max_issue_us'],idle)
            counters['in_wait_us']+=(now-start)//1000
            last_in=now
            if rx.fragments[3]>before[0]:
                if last_video is not None:
                    gap=(now-last_video)//1000
                    if gap>counters['gap_us']:
                        counters['gap_header']=rx.fragments[3]
                        counters['gap_previous_header']=prior_header
                        counters['gap_us']=gap
                        for key in ('outside_ns','longest_ns','in_ns','failed_ns','failures'):
                            counters['gap_'+key]=window[key]
                        for kind in ('after_music','within_music','other','retry'):
                            for unit in ('ns','count'):
                                field=kind+'_'+unit
                                counters['gap_'+field]=window[field]
                        counters['gap_started_open']=prior_open
                        counters['gap_tail_bytes']=prior_tail
                        counters['gap_read_calls']=rx.read_calls-prior_reads
                        counters['gap_read_ns']=window['in_ns']+window['failed_ns']
                        counters['gap_video_out']=tx.counts[3]-prior_tx
                        counters['music_in_gap']=rx.counts[4]-prior_audio
                        counters['in_calls']=rx.read_calls-prior_reads
                        counters['since_video_out_us']=-1 if last_out is None else (now-last_out)//1000
                window.clear()
                # A final fragment may span several USB reads. A remaining
                # payload is not evidence that another header must follow.
                prior_tail=rx.left if rx.ch==3 and rx.end else 0
                prior_open=int(3 in rx.open_channels and not prior_tail)
                prior_header=rx.fragments[3]
                prior_tx=tx.counts[3]
                last_video=now
                prior_audio=rx.counts[4]
                prior_reads=rx.read_calls
        elif tx.counts[3]>before[1]:
            last_out=now
        return result
    phone.backend.invoke=sample
    return counters


def gap_summary(flow, video):
    """Join by consecutive header numbers, never by similar elapsed times."""
    result = {'resume': 'unknown'}
    n = video.get('gap_header', 0)
    if (n >= 2 and n == flow.get('gap_header') and n-1 == flow.get('gap_previous_header')
            and not video.get('invalid') and video.get('last') in (0, 1)
            and video.get('was_open') in (0, 1)
            and video['was_open'] == flow.get('gap_started_open')
            and video.get('first') == 1-video['was_open']):
        result['resume'] = 'continuation' if video['was_open'] else 'new'
        result['last'] = video['last']
    kinds = ('after_music', 'within_music', 'other', 'retry')
    if (sum(flow.get('gap_'+k+'_ns', 0) for k in kinds) == flow.get('gap_outside_ns')
            and sum(flow.get('gap_'+k+'_count', 0) for k in kinds)
            == flow.get('gap_read_calls', -1) + flow.get('gap_failures', 0)):
        result['outside_mean_ms'] = {
            k: round(flow['gap_'+k+'_ns'] / flow['gap_'+k+'_count'] / 1e6, 3)
            for k in kinds if flow.get('gap_'+k+'_count')}
    return result
