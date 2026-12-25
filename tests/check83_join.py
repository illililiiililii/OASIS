"""PC fault fixture only. Prove abandoned callbacks don't retain the guest."""
import gc
import json
import threading
import weakref
from unittest import TestResult

import psutil
from test_oasis_async import Handoff
from oasis_async import _arenas


def cycle(name):
    test=Handoff(name)
    result=TestResult()
    test.run(result)
    if not result.wasSuccessful():
        raise RuntimeError((result.failures,result.errors))
    return weakref.ref(test.arm),weakref.ref(test.dsp)


def main():
    process=psutil.Process()
    start=len(_arenas)
    names=('test_close_from_barrier_never_reads_retired_job',
           'test_close_from_probe_does_not_resurrect_barrier',
           'test_nested_poll_cannot_invoke_same_probe_twice',
           'test_restart_only_after_retirement_and_join')
    for round_id in range(8):
        refs=[ref for _ in range(4) for name in names for ref in cycle(name)]
        gc.collect()
        if len(_arenas)!=start or any(ref() is not None for ref in refs):
            raise RuntimeError('guest or worker retained')
        if any(t.name.startswith('oasis-') for t in threading.enumerate()):
            raise RuntimeError('worker remains')
        mem=process.memory_info()
        print(json.dumps(dict(cases=(round_id+1)*16,threads=process.num_threads(),
                              handles=process.num_handles() if hasattr(process,'num_handles') else process.num_fds(),
                              rss=mem.rss,private=getattr(mem,'private',None))))


if __name__=='__main__':
    main()
