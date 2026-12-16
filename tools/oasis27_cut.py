"""OASIS .061 interrupted-write lab. No physical media."""
import os
from oasis26_oem import (RUN, ROOT, BUILD, CLOCK, STOCK, inspect, verify_stage,
                         file_hash, phase)

PREPARED=(RUN/'install-prepared/writes.bin','8a99dcb6caec5bf901407a4436be82b3089b4031a43fdb22a0b53aad0fb95d64')


def setup():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert file_hash(STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    assert file_hash(CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    verify_stage(ROOT)
    os.environ.update(GD13MY_CLOCK_DLL=str(CLOCK),GD13MY_OBSERVE_ROOT_STORE='1',
                      GD13MY_LOCAL_ROM=str(BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'))


if __name__=='__main__':
    setup()
    chain=[PREPARED]
    phase('ordered27',chain,'applied',ROOT,ordered=True)
    print(inspect(chain)['volume_sha256'])
