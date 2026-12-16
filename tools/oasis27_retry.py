"""Reboot a strictly pinned whole-command cut in a separate volatile guest."""
import sys
import json
from oasis27_cut import PREPARED, setup
from oasis26_oem import RUN, ROOT, inspect, phase, file_hash
from oasis27_analyze import LAB, analyze


def retry(n):
    setup()
    assert n in (3554,3555,6779)
    assert file_hash(LAB/'oem.mmc')=='dcf1b70e9f400058ffd5af096732d4f4c3d2f5a963b04df3f83e74548847c136'
    cut=LAB/f'cut-{n}.bin'
    report=analyze(LAB,[PREPARED],emit=n)
    print(json.dumps(report),flush=True)
    chain=[PREPARED,(cut,file_hash(cut))]
    try:
        inspect(chain)
    except ValueError as exc:
        print('Rejected before reboot:',exc,flush=True)
    else:
        raise ValueError('Cut was not rejected')
    name=f'retry27-{n}'
    phase(name,chain,'applied',ROOT,ordered=True)
    check=inspect(chain)
    (RUN/(name+'.json')).write_text(json.dumps(check,indent=2))
    print(json.dumps(analyze(RUN/name,chain[:-1])),flush=True)
    print(check['members'],check['volume_sha256'])


if __name__=='__main__':
    retry(int(sys.argv[1]))
