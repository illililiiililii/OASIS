"""Measure the unchanged video lease and 768,000-byte destination checks."""
from hashlib import sha256
import json
from statistics import median
from time import perf_counter_ns, thread_time_ns

from host92_video import INPUT, OUTPUT, ranges
from oasis89_cp import address_registers, scalar_registers
from page92_pc import Pages, PIN
from test_page92 import example, table


def exercise(split):
    guest=example()
    cpu=guest.cpu
    if split:
        table(cpu)
    current=Pages(cpu)
    # Each picture revalidates the full decoder lease twice. Include both
    # packed destination halves exactly as in VideoDevice.paint().
    jobs=[(0x400010,INPUT+OUTPUT)]*2+[(0x600010,384000),(0x600010+384000,384000)]
    def picture(reader):
        return [ranges(guest,p,n,True,pages=reader) for p,n in jobs]
    n=8
    with address_registers(cpu),scalar_registers(cpu):
        ref=picture(None)
        assert picture(current)==ref
        batches=[]
        for reader in (None,current,current,None)*2:
            before=thread_time_ns()
            start=perf_counter_ns()
            for _ in range(n):
                assert picture(reader)==ref
            elapsed=perf_counter_ns()-start
            cost=thread_time_ns()-before
            batches.append(dict(native=reader is current,wall_ms=round(elapsed/n/1e6,4),
                                cpu_ms=round(cost/n/1e6,4)))
    def medians(key):
        return [round(median(x[key] for x in batches if x['native']==flag),4) for flag in (False,True)]
    return dict(split=split,pictures_per_batch=n,batches=batches,
                pages=sum(((p&4095)+size+4095)//4096 for p,size in jobs),
                physical_spans=list(map(len,ref)),digest=sha256(json.dumps(ref).encode()).hexdigest(),
                median_wall_ms=medians('wall_ms'),median_cpu_ms=medians('cpu_ms'))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checked measurements only')
    print(json.dumps(dict(sha256=PIN,cases=[exercise(False),exercise(True)]),indent=2))
