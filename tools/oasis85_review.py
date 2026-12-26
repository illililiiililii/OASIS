"""Strict local review of two current Gate47 logs, never an installation grant."""
import argparse
import json
from pathlib import Path
import sys

from gates45_check import baseline
from oasis77_field import evidence, budget


def reserves(report):
    if report['status']=='STOP':
        return report
    report['preinstall_reserves']={}
    for name,minimum in (('DiskA',32<<20),('DiskA3',8<<20)):
        volume=report['volumes'].get(name,{})
        actual=min(volume.get('free',0),volume.get('available',0))
        report['preinstall_reserves'][name]=dict(minimum=minimum,available=actual)
        if actual<minimum:
            report['flags'].append(name+'_preinstall_reserve')
    if report['flags']:
        report['assessment']='review_flags'
    return report


def review(folder):
    if not __debug__:
        raise RuntimeError('enable assertions')
    root=evidence._local(folder)
    # Gate47 reports all 119 files itself, including Shared and model.bin.
    # Verify the reference used by the inherited checker before comparison.
    if len(baseline()['stock_app'])!=119:
        raise ValueError('unexpected stock inventory')
    return reserves(budget(evidence.inspect(root/'A',root/'B')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    try:
        result=review(p.parse_args().folder)
        print(json.dumps(result,indent=2))
        sys.exit(3 if result['status']=='STOP' else 2 if result.get('flags') else 0)
    except (ValueError,TypeError,AssertionError,OSError,LookupError,RuntimeError):
        print('Evidence missing or inconsistent. Installation HOLD.')
        sys.exit(1)
