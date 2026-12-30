"""Replay only meter bits into a withdrawn Windows route panel. No input to CE."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tkinter as tk

from oasis92_levels import Panel,Recent,signals,route_label,hint


def check(source=None):
    if not __debug__:
        raise ValueError('checks required')
    root=tk.Tk()
    root.withdraw()
    view=Panel(root,None)
    w=Counter()
    labels=Counter()
    recent=Recent()
    quiet=[]
    try:
        root.after_cancel(view.task)
        view.task=None
        title='최근 20회 측정   ·   00:00:00'
        def show(bits,row=None):
            raw=[tuple(int(bool(v&mask)) for mask in (1,2,4)) for v in bits]
            counts=signals(raw)
            if row is not None:
                assert all(row[k]==n for k,n in counts.items()) and row['n']==len(bits)==20
                if source.startswith('outputs'):
                    recent.add(source,row['begin'],row['end'],bits)
            note=hint(counts,recent.rows)
            view.show(title,note,counts,bits,recent.rows)
            assert view.note.cget('text')==note
            if 'AA에서 재생' in note:
                assert not any(bits)
                quiet.append(sum(labels.values()))
            root.update_idletasks()
            word,color=route_label(bits)
            assert view.path.cget('text')==word and view.path.cget('fg')==color
            assert view.trace==bits
            assert view.subtitle.cget('text')==title
            spec=view.path.master
            w['header']=max(w['header'],spec.winfo_reqwidth()+32)
            w['note']=max(w['note'],view.note.winfo_reqwidth()+32)
            labels[word]+=1
        if source is not None:
            if source not in ('periods4','outputs18','outputs19','outputs20','outputs23'):
                raise ValueError('use a known PC52 bit trace')
            path=Path(__file__).resolve().parents[2]/'Workspace/astra92'/(source+'.out')
            for row in map(json.loads,path.read_bytes().splitlines()):
                if 'default_100ns' not in row:
                    show(tuple(row['states']),row)
        else:
            for a,b in product(range(8),repeat=2):
                for n in (1,2,10,18,19):
                    show((a,)*n+(b,)*(20-n))
        assert labels and max(w.values())<=675,w
        if source=='outputs19':
            assert quiet==list(range(175,196)),quiet
        if source=='outputs23':
            assert quiet==list(range(177,197)),quiet
        view.stop('측정 중지','')
        assert not view.trace and not view.path.cget('text')
        print(json.dumps(dict(source=source,windows=sum(labels.values()),width=w,labels=labels,quiet=quiet),ensure_ascii=False))
    finally:
        view.close()


if __name__=='__main__':
    check(*sys.argv[1:])
