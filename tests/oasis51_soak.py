"""Exercise the prepared ARM DLL across continuous AUs and session resets."""
from array import array
from hashlib import sha256
from pathlib import Path
from time import perf_counter
import json
import sys

import av
from oasis50_compare import packets, wrap
from oasis50_dll import Library


def exercise(path, sessions=3, count=1200):
    assert sha256(path.read_bytes()).hexdigest()=='a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'
    arm=Library(path)
    asc=bytes.fromhex('1190')
    aus=[bytes(p) for p in packets()]
    expected=[]
    ref=av.CodecContext.create('aac_fixed','r')
    ref.extradata=asc
    for i in range(count):
        f,=ref.decode(av.Packet(aus[i%len(aus)]))
        expected.append(array('h',(x>>16 for pair in zip(*(array('i',bytes(p))[:1024]
                               for p in f.planes)) for x in pair)))
    plateau=None
    for adts in (True,False):
        sequence=[wrap(x) if adts else x for x in aus]
        timings=[]
        worst=0
        for _ in range(sessions):
            assert arm.start(asc)==0
            elapsed=0
            for i,reference in enumerate(expected):
                data=sequence[i%len(sequence)]
                start=perf_counter()
                out=arm.decode(data,adts)
                elapsed+=perf_counter()-start
                worst=max(worst,max(abs(x-y) for x,y in zip(array('h',out),reference,strict=True)))
                if i>=64 and i%64==0:
                    memory=(arm.call('used'),arm.committed)
                    if plateau is None:
                        plateau=memory
                    assert memory==plateau,(i,memory,plateau)
            assert worst<=1 and arm.stop()==0
            timings.append(round(elapsed*1000/count,4))
        print(json.dumps(dict(adts=adts,frames=count*sessions,ms_per_call=timings,
                              max_delta=worst,heap_commit=plateau,peak=arm.peak)),flush=True)
    arm.detach()
    assert not arm.committed and not arm.reserved
    print('detached',arm.high,arm.committed,arm.reserved)


if __name__=='__main__':
    exercise(Path(sys.argv[1]))
