"""Repartition the 11:00 meter samples without modifying or reordering them."""
from itertools import pairwise
import json
import tkinter as tk

from check95_hour import read,verify_counts,WORK
from oasis92_levels import Panel,Recent,signals,quiet_after_ce,hint


def playback():
    data=read(WORK,'outputs23')
    assert len(data)==396 and all(0<=y['begin']-x['end']<.05 for x,y in pairwise(data))
    bits=[]
    for r in data:
        verify_counts(r)
        bits.extend(r['states'])
    out=[]
    for shift in range(20):
        window=[(k,tuple(bits[k:k+20])) for k in range(148*20+shift,178*20+shift,20)]
        assert len(window)==Recent.limit and not any(window[-1][1])
        assert quiet_after_ce(window),shift
        out.append(window)
    return out


def check():
    if not __debug__:
        raise ValueError('checks required')
    windows=playback()
    root=tk.Tk()
    root.withdraw()
    view=Panel(root,None)
    try:
        root.after_cancel(view.task)
        view.task=None
        counts=signals([(0,0,0)]*20)
        for rows in windows:
            note=hint(counts,rows)
            view.show('11시 기록 재생',note,counts,rows[-1][1],rows)
            root.update_idletasks()
            assert view.path.cget('text')=='신호 없음' and 'AA에서 재생' in view.note.cget('text')
            assert view.note.winfo_reqwidth()+32<=675
        view.stop('측정 중지','')
        assert not view.trace and not view.rows and not view.note.cget('text')
        print(json.dumps(dict(alignments=len(windows),source='outputs23',cleared=True)))
    finally:
        view.close()


if __name__=='__main__':
    check()
