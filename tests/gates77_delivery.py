"""Rehearse the files in the field folders with virtual APIs only."""
from gates47_arm import Probe
from gates46_sw import Choice
from oasis77_field import TARGET,check,evidence

def verify():
    if not __debug__:raise RuntimeError('checks required')
    base=TARGET/'Gate0/USB'
    check(base,'Gate0')
    exe=base/'OASIS43/gate0_probe.exe'
    for mode,rc in [('internal',80),('nonusb',80),('alias',80),('missing',81),('used',82),
                    ('short',91),('flush',91),('readback',91),('unknown',20),('present',20)]:
        log=Probe(exe,mode).run_gate(rc)
        assert b'BEFORE_' not in log
        if mode in ('unknown','present'):
            assert evidence.analyze(log)['status']=='STOP'
    assert b'END OK' in Probe(exe,'normal').run_gate(0)
    assert b'END PARTIAL' in Probe(exe,'truncated').run_gate(1)
    check(base,'Gate0')
    base=TARGET/'SW/USB'
    check(base,'SW')
    exe=base/'OASIS43/sw_decode_bench.exe'
    for mode,rc in [('internal',80),('alias',80),('used',82),('flush',91),('readback',91)]:
        Choice(exe,[],mode).run_gate(rc)
    log=Choice(exe,['STOP']).run_gate(20)
    assert b'FAIL stop_budget' in log and b' OPEN ' not in log
    assert b'mask=15 hz=1000 gops=1 ' in log
    check(base,'SW')
    print('Gate0 12, SW 6. No physical USB or decoder performance measurement.')


if __name__=='__main__':verify()
