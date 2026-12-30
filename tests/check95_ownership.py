"""Measure read-only Windows COM string ownership cost on a stable output pair."""
import gc
import json
from time import perf_counter

from oasis92_levels import current,locate
from oasis92_sink import endpoint_id


def profile(pid):
    if not __debug__:
        raise ValueError('identity checks required')
    import psutil
    self=psutil.Process()
    owner=locate(pid)
    (service,key),endpoint,pair=current(*owner)
    def batch(n):
        for _ in range(n):
            assert (endpoint_id(endpoint._dev),*(s.InstanceIdentifier for s in pair))==key
            assert pair[0].DisplayName.endswith(' A2DP SNK)')
            assert pair[1].InstanceIdentifier==key[2]
    batch(80)
    def read():
        assert current(*owner)[0]==(service,key)
        gc.collect()
        return [self.memory_info().private,self.num_handles(),self.num_threads()]
    rows=[read()]
    t=perf_counter()
    for _ in range(6):
        batch(300)
        rows.append(read())
    return dict(sets=1800,elapsed_s=round(perf_counter()-t,3),private_handles_threads=rows,
                private_delta=rows[-1][0]-rows[0][0])


if __name__=='__main__':
    import sys
    print(json.dumps(profile(int(sys.argv[1])),allow_nan=False))
