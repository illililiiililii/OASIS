"""Verify the synchronous short guide borrow against the prior ARM observations."""
import json
from check188_worker import check
from check197_leases import run
from check198_compare import read
from check198_sweep import sweep
from check200_follow import integrated
from check203_ownership import trial


def compare(*args):
    depth=trial(*args,4)
    assert depth['headers']==4
    earlier=read('fragment196')['session'][1]
    for name in ('wrap','tail','refuse'):
        row=depth[name]
        assert all(row[k]==earlier[k] for k in ('size','count','video','bytes','blocks','sha256','all_ack_after_output'))
    passed=[]
    for label,fn in [('sweep198',sweep),('lease197',run),('follow200',integrated)]:
        current=json.loads(json.dumps(fn(*args)))
        assert current==read(label)['session'],label
        passed.append(label)
    return dict(identical=passed,ownership=depth)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(check(compare,split=True,idle=True,packet=True),indent=2))
