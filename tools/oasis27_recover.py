"""Isolated adverse case only. Reboot the 27C failed state with a distinct,
pinned stock-return tree. No marker edits, menu simulation, or device access.
A remaining update marker is NOT independent recovery or install approval.
"""
import json
import sys
from oasis27_cut import setup
from oasis27_full import inspect
from oasis27_cycle import (RUN, MANIFEST, RETURN, verify_stage, phase, verify,
                           check, analyze, file_hash)


def run():
    setup()
    failure=inspect()
    assert failure['errors112']==16 and failure['refusal']
    MANIFEST[RETURN]='259a8756808bdcad34f30a10a5de4fbead9d421d267381a0360be2c8ef543f2e'
    verify_stage(RETURN)
    chain=[(RUN/'side27-install-prepared/writes.bin','a7c46168962a97b697801dbf75ef9782acd3b070b8083d8366dc770e6b1b487d'),
           (RUN/'side27-install-applied/writes.bin',failure['trace']['journal'])]
    if sys.argv[1:] not in ([],['--after-fault']):
        raise ValueError('Unknown recovery branch')
    # Separate fork at the original failure, without the no-USB boot's rename.
    name='side27-rejected-return'
    if sys.argv[1:]:
        fault=RUN/'side27-rejected-cold'
        fault_report=json.loads((fault/'report.json').read_bytes())
        assert fault_report['usb_storage'] is None and not fault_report['stock_menu']
        assert b'CStateSystemFault::onEntry for 0x11' in (fault/'oem.serial.log').read_bytes()
        chain.append((fault/'writes.bin','f7c8220303d3c616fe3ca2655d245b4b2fde42d93238ad8c257f6c66c440a9fb'))
        name='side27-after-fault-return'
    phase(name,chain,'applied',RETURN,ordered=True,restore=True)
    verify_stage(RETURN)
    trace=analyze(RUN/name,chain[:-1])
    print(json.dumps(trace),flush=True)
    outcome=check(chain,True)
    assert outcome['members']==119
    print('Full official APP',outcome['volume_sha256'],flush=True)
    order=verify(RUN/name/'oem.allocation.jsonl',RETURN/'archive')
    assert order['members']==117
    phase(name+'-cold',chain,None,RETURN,restore=True)
    after=check(chain,True)
    assert after['members']==119
    print('Cold official APP',after['volume_sha256'],flush=True)


if __name__=='__main__':
    run()
