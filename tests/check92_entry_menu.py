"""Collect home ownership transitions without changing PC50 touch deadlines."""
import json
import re
import sys

from check92_fault import Fault, run
from entry92_pc import vector_entry
from view_gd13my import NAVIGATION_AGREED, NAVIGATION_READY


WORDS=(NAVIGATION_AGREED,NAVIGATION_READY,b'I30_HOME enter',b'I30_HOME leave',
       b'I30_HOME radio snapshot received',b'I30_HOME stock display preemption',
       *(b'O63 '+v for v in b'shot owner display geometry created refused exposed occluded hidden revoked vacant foreign render child'.split()))
MATCH=re.compile(b'|'.join(map(re.escape,WORDS)))
SPAN=max(map(len,WORDS))-1


class Menu(Fault):
    def run_window(self,seconds):
        self.observed=[]
        self.last_length=self.checked=0
        assert self.phone_port is None
        with vector_entry(self.cpu):
            return super().run_window(seconds)

    def publish_frame(self):
        text=self.uart.output
        if len(text)!=self.last_length:
            self.last_length=len(text)
            for m in MATCH.finditer(text,self.checked):
                self.observed.append((self.clock_ticks(),WORDS.index(m.group())))
                self.checked=m.end()
            self.checked=max(self.checked,len(text)-SPAN)
        super().publish_frame()

    def conclude(self,stop):
        with (self.output.parent/'entry92.json').open('x') as out:
            json.dump(self.observed,out)
        super().conclude(stop)


if __name__=='__main__':
    tag,=sys.argv[1:]
    if not __debug__ or not tag.isalnum() or not tag.startswith('alone89mapEntry92'):
        raise ValueError('new PC menu run required')
    run(tag,candidate=50,trial=Menu)

def report(tag='alone89mapEntry921'):
    """Preserve the original late-initial failure separately from frame checks."""
    from check92_walk_report import compare, read, ROOT
    if not __debug__:
        raise ValueError('checks required')
    result=compare(tag)
    events=read(ROOT/tag/'entry92.json')
    panel=read(ROOT/tag/'panel89.json')
    assert events==sorted(events,key=lambda t:t[0]) and panel['tag']==tag
    def first(key):
        return next(t for t,i in events if WORDS[i]==key)
    reference=panel['ready']
    assert first(NAVIGATION_AGREED)<=first(NAVIGATION_READY)<=reference
    assert first(b'I30_HOME enter')<=panel['events'][0]['tick']
    result['observations_ms_from_ready']=[
        [WORDS[i].decode('ascii'),round((t-reference)*1000/32768,2)] for t,i in events]
    result['limit_observed_ms']=round((panel['late']-reference)*1000/32768,2) if panel['late'] else None
    return result
