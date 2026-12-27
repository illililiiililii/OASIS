"""Local Gate 0 comparison only. Avoid printing user-specific paths or credential names."""
from pathlib import Path
import json
import re
import sys
from gates43_results import summarize_bytes

BASE=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis45/inventory.json'
RB='/application/av/rbmedia_lit.gcf'
MANAGER='/application/ucomh_new.exe'


def compare(log):
    with log.open('rb') as f:
        return compare_bytes(f.read(1048577))


def compare_bytes(data):
    if not __debug__:
        raise RuntimeError('Assertions required')
    report=summarize_bytes(data)
    lines=data.decode('ascii').splitlines()
    if report['tool']!='gate0_probe' or not re.fullmatch(r'install.a_absent tick=\d+',lines[2]):
        raise ValueError('Expected a completed Gate47 inventory')
    reference=json.loads(BASE.read_bytes())
    factory=reference['stock_app']
    actual=inventory(lines)
    if len(factory)!=119:raise ValueError('Reference inventory changed')
    if sum(r['bytes'] for r in actual.values())!=report['app']['bytes']:
        raise ValueError('APP byte total mismatch')
    different=[p for p in factory if p in actual and actual[p]!=factory[p]]
    missing=sorted(factory.keys()-actual.keys())
    credentials=sum(s.startswith('CREDENTIAL_NAME ') for s in lines)
    report.update(missing=missing,changed=sorted(different),extra_count=len(actual.keys()-factory.keys()),
                  credential_name_count=credentials,rb_hash_match=actual.get(RB)==factory[RB],
                  manager_hash_match=actual.get(MANAGER)==factory[MANAGER],
                  manager_a009=actual.get(MANAGER)==reference['a009_app'][MANAGER],
                  match_119=actual==factory and not credentials and report['status']=='OK',
                  placement='unverified',installation='HOLD')
    return report


def inventory(lines):
    """Return the normalized APP entries of a previously framed Gate47 log."""
    actual={}
    for s in lines:
        if not s.startswith('APP '):continue
        match=re.fullmatch(r'APP \\DiskA(\\(?:(?:Application|Shared)\\\S+|model\.bin)) size=(\d+) sha256=([0-9a-f]{64})',s,re.I)
        if not match:raise ValueError('Malformed APP entry')
        path,n,digest=match.groups()
        path=re.sub('%([0-9a-fA-F]{4})',lambda m:chr(int(m[1],16)),path).replace('\\','/').lower()
        if path in actual or any(c in ('','.','..') for c in path.split('/')[1:]):
            raise ValueError('Duplicate or invalid path')
        actual[path]=dict(bytes=int(n),sha256=digest)
    return actual


if __name__=='__main__':
    r=compare(Path(sys.argv[1]))
    print(json.dumps(r,indent=2))
    sys.exit(0 if r['match_119'] else 2)
