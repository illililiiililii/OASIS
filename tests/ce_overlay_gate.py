"""Check a qualified and a stale SDK provider without making an APP."""
import argparse
from hashlib import sha256
from pathlib import Path

from build_ce_sdk_probes import audit
from verify_ce_ddraw_output import require_revocation


class Once:
    def __init__(self, path):
        self.name, self.data, self.calls = path.name, path.read_bytes(), 0

    def read_bytes(self):
        self.calls += 1
        assert self.calls == 1
        return self.data


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('rom','current','stale'):
        p.add_argument(k,type=Path)
    a = p.parse_args()
    if not __debug__:
        p.error('assertions required')
    for path, expected in ((a.current,True),(a.stale,False)):
        source = Once(path)
        result = audit(source,'ddraw-output',a.rom)
        assert result['sha256'] == sha256(source.data).hexdigest()
        try:
            require_revocation(source.data,a.rom)
        except ValueError as exc:
            if expected or 'camera revocation' not in str(exc):
                raise
        else:
            assert expected
        print(result['sha256'], 'accepted' if expected else 'blocked')
