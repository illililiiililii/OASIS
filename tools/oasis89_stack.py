"""Opt-in, bounded host observations on the CE test thread. No register or device reads."""
from collections import Counter
import sys
from threading import Thread, Event, get_ident
from time import perf_counter_ns, thread_time_ns


def stack_at(tid):
    frame=sys._current_frames().get(tid)
    if frame is None:
        raise RuntimeError('test thread no longer running')
    names=[]
    # No locals, paths, arguments or object reprs are saved.
    while frame is not None and len(names)<24:
        code=frame.f_code
        unit=code.co_filename.replace('\\','/').rsplit('/',1)[-1]
        names.append(unit+'@'+code.co_name)
        frame=frame.f_back
    return tuple(names)


class Observer:
    def __init__(self):
        self.closed=Event()
        self.worker=None
        self.fault=None
        self.calls=Counter()
        self.gaps=Counter()
        self.count=0
        self.capped=0

    def add(self,stack,elapsed_ns):
        # Saturate labels, never allocate an unbounded list on a long run.
        stack=stack[:8]
        if len(self.calls)>=2048 and stack not in self.calls:
            stack=('other',)
            self.capped+=1
        self.calls[stack]+=1
        self.gaps[min(elapsed_ns//1000000,200)]+=1
        self.count+=1

    def sample(self):
        start=thread_time_ns()
        mark=perf_counter_ns()
        i=0
        try:
            while not self.closed.wait((31+i%31)/1000):
                tick=perf_counter_ns()
                self.add(stack_at(self.tid),tick-mark)
                mark=tick
                i+=19
        except Exception as err:
            self.fault=type(err).__name__
        finally:
            self.cost=thread_time_ns()-start

    def __enter__(self):
        if self.worker is not None:raise RuntimeError('single use')
        self.tid=get_ident()
        self.worker=Thread(target=self.sample,name='ce89-sampler',daemon=True)
        self.worker.start()
        self.start=perf_counter_ns()
        self.cpu=thread_time_ns()
        return self

    def __exit__(self,kind,value,tb):
        self.cpu=thread_time_ns()-self.cpu
        self.wall=perf_counter_ns()-self.start
        self.closed.set()
        self.worker.join(timeout=2)
        if kind is None and (self.worker.is_alive() or self.fault):
            raise RuntimeError('invalid host observation',self.fault)

    def report(self):
        if (not self.count or self.fault or not self.closed.is_set()
                or self.worker.is_alive() or self.count!=sum(self.calls.values())):
            raise RuntimeError('incomplete host observation')
        direct=Counter()
        modules=Counter()
        for stack,hits in self.calls.items():
            direct[stack[0]]+=hits
            modules[stack[0].partition('@')[0]]+=hits
        return dict(wall_ns=self.wall,main_cpu_ns=self.cpu,sampler_cpu_ns=self.cost,
                    observations=self.count,overflow=self.capped,gap_ms_to_200=sorted(self.gaps.items()),
                    direct=direct.most_common(32),modules=modules.most_common(24),
                    stacks=self.calls.most_common(64))
