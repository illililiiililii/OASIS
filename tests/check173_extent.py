"""Private SW build with copy-time loss and route observations. Baseline pins remain active."""
from check89_identity import bench
from check170_extent import verify


if __name__=='__main__':
    with bench('copy173') as (_,__,dll):
        verify(dll)
        print('copy173 bytes',len(dll),flush=True)
