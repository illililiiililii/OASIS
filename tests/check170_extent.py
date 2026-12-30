"""Require both SW decoder interfaces in the isolated .061 guest."""
from check89_identity import bench
from check96_route_extent import check
from oasis91_runtime import require_sw, DYNAMIC, SYMBOLS


def verify(dll):
    check(dll)
    providers={p.name:p.read_bytes() for p in DYNAMIC if p.name in SYMBOLS}
    assert require_sw(dll,providers)['required']==9
    for label in ('OASIS.77.Wave','OASIS.77.Monitor','OASIS.61.Service'):
        assert (label+'\0').encode('utf-16le') in dll, label
    print('SW170 interfaces verified',len(dll),flush=True)


if __name__=='__main__':
    with bench('route170') as (_,__,dll):
        verify(dll)
