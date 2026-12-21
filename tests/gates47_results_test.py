"""Run directly with tools on the import path. Fixtures contain no credential material."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json

from gates47_results import BASE,RB,compare
from gates47_media import PINS,ROOT,validate
from gates46_media import validate as validate_sw, ARCHIVE


def expect_reject(fn,*args):
    try:
        fn(*args)
    except (ValueError,AssertionError):
        return
    raise AssertionError('unexpected acceptance')


def verify(tmp):
    for name in PINS:
        archive=ROOT/'field47'/('OASIS47-'+name+'-HOLD.zip')
        validate(archive,name)
        with ZipFile(archive) as zip:
            files={k:zip.read(k) for k in zip.namelist()}
        for extra in ('install.a','install.ini','GD13MY/APP.hdr','AVNRecovery.exe','OASIS43/other.exe'):
            bad=tmp/'bad.zip'
            with ZipFile(bad,'w') as z:
                for k,data in files.items():z.writestr(k,data)
                z.writestr(extra,b'')
            expect_reject(validate,bad,name)
    validate_sw(ARCHIVE)
    reference=json.loads(BASE.read_bytes())
    path=tmp/'gate0_probe.log'
    def emit(rows):
        lines=['OASIS43 gate0_probe NEW','BEGIN gate0_probe tick=0','install.a_absent tick=1']
        for p,item in rows.items():
            name=p.replace('/','\\')
            lines.append(f"APP \\DiskA{name} size={item['bytes']} sha256={item['sha256']}")
        lines.append(f"APP_SUMMARY files={len(rows)} bytes={sum(i['bytes'] for i in rows.values())}")
        lines.append('END OK tick=5')
        path.write_bytes(('\r\n'.join(lines)+'\r\n').encode())
    rows=reference['stock_app']
    emit(rows)
    assert compare(path)['match_119']
    emit(reference['a009_app'])
    assert compare(path)['manager_a009'] and not compare(path)['match_119']
    emit(rows|{RB:{**rows[RB],'sha256':'0'*64}})
    assert not compare(path)['rb_hash_match'] and not compare(path)['match_119']
    emit(rows|{RB.upper():rows[RB]})
    expect_reject(compare,path)
    path.write_bytes(path.read_bytes()[:-4])
    expect_reject(compare,path)
    print('verified four archives, rejected 15 mixed archives, checked five APP fixtures')


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory() as t:verify(Path(t))
