"""Passive, bounded counters on the already completed host USB calls."""
from collections import Counter
from time import monotonic_ns


def follow(phone, rx, tx, clock=monotonic_ns):
    counters=Counter()
    invoke=phone.backend.invoke
    last_in=last_video=last_out=None
    prior_audio=prior_reads=0

    def sample(fn,*args,**kwargs):
        nonlocal last_in,last_video,last_out,prior_audio,prior_reads
        name=getattr(fn,'__name__','')
        if name not in ('read','write'):
            return invoke(fn,*args,**kwargs)
        before=rx.fragments[3],tx.counts[3]
        start=clock()
        try:
            result=invoke(fn,*args,**kwargs)
        except Exception:
            counters[name+'_exception']+=1
            raise
        now=clock()
        if name=='read':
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
                        counters['gap_us']=gap
                        counters['music_in_gap']=rx.counts[4]-prior_audio
                        counters['in_calls']=rx.read_calls-prior_reads
                        counters['since_video_out_us']=-1 if last_out is None else (now-last_out)//1000
                last_video=now
                prior_audio=rx.counts[4]
                prior_reads=rx.read_calls
        elif tx.counts[3]>before[1]:
            last_out=now
        return result
    phone.backend.invoke=sample
    return counters
