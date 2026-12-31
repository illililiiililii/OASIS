"""Check late split fragments without changing timestamps, limits or the USB peer."""
import json
import sys
from check188_worker import check
from check202_slots import layout
from check205_arm import verify


def candidate(exercise):
    return check(exercise,split=True,idle=True,packet=True,reserve=True,cadence=True)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['arm'],['layout']):
        raise ValueError('arm or layout required with assertions enabled')
    if sys.argv[1]=='layout':
        candidate(layout)
    else:
        print(json.dumps(candidate(verify),indent=2))
