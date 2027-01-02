"""Standalone field-kit smoke test with marked synthetic, local-only Gate 0 files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess,sys
from unittest.mock import patch

from test_oasis86_visit import fixture
from gates47_results import MANAGER
from oasis92_inventory import side95,side94,baseline
from oasis92_visit import PHASE
from oasis92_verify import digest

KIT=Path(__file__).resolve().parents[2]/'OASIS95_FIELD_PC-HOLD'
SCRIPT=KIT/'07_PC분석/tools/oasis92_visit.py'


def visit(root,*options):
    p=subprocess.run([sys.executable,'-E','-B','-S','-X','utf8',str(SCRIPT),str(root),*options],
                     cwd=root,capture_output=True,timeout=60)
    assert p.returncode==2 and not p.stderr
    if '--brief' in options:return p.stdout.decode()
    r=json.loads(p.stdout)
    assert r['installation']=='HOLD' and r['physical_origin']=='unverified'
    assert r['rb_placement'] is None and r['dsp'] is None
    return r


def run():
    if not __debug__ or SCRIPT.resolve(strict=True)!=SCRIPT:
        raise ValueError('isolated R17 PC field kit required')
    pin=digest(SCRIPT)
    checklist=KIT/'08_현장안내/점검표_항목.txt'
    sheet=digest(checklist)
    assert sheet=='78e02fa8bf88b0529d0e2f258522e6a9be49582b813bc0d237dd73a30bbb8209'
    app=side95()
    stock=baseline()['stock_app']
    extra=sorted(app.keys()-stock.keys())
    assert len(extra)==7 and '/application/navi/oasisav.gcf' in extra
    with TemporaryDirectory(prefix='synthetic-oasis95-') as d:
        root=Path(d).resolve()
        def stage(name,inventory):
            with patch('test_oasis86_visit.baseline',return_value={PHASE[name]:inventory}):
                data=fixture(name).replace(b'hour=1 ',('hour=%d '%(list(PHASE).index(name)+1)).encode())
            for tag in ('A','B'):
                out=root/name/tag/'gate0_probe.log'
                out.parent.mkdir(exist_ok=True,parents=True)
                out.write_bytes(data)
            return out
        for name in PHASE:
            stage(name,baseline()['stock_app'] if PHASE[name]=='stock_app' else app)
        current=visit(root,'--r17')['inputs']
        counts=[current[phase]['verified']['files'] for phase in PHASE]
        assert counts==[119,126,126,119]
        assert 'A011-R17' in visit(root,'--r17','--brief')
        assert 'verified' not in visit(root,'--r16')['inputs']['return-pre']
        stage('return-pre',side94())
        assert 'verified' not in visit(root,'--r17')['inputs']['return-pre']
        for key in extra:
            stage('return-post',stock|{key:app[key]})
            residual=visit(root,'--r17')['inputs']['return-post']
            assert 'verified' not in residual
            fault=residual['interruption']
            assert fault['additions']==1 and fault['stock_edits']==11
            assert fault['safe_to_retry'] is False and fault['activation']=='HOLD'
        stage('return-post',stock)
        damaged=app.copy()
        del damaged[MANAGER]
        log=stage('return-pre',damaged)
        check=visit(root,'--r17')['inputs']['return-pre']['interruption']
        assert check['manager']=='absent' and check['bootable'] is None and check['safe_to_retry'] is False
        log.write_bytes(log.read_bytes()+b'\r\n')
        assert 'return-pre:invalid_or_different_copies' in visit(root,'--r17')['issues']
    assert digest(SCRIPT)==pin
    return dict(synthetic=True,release=False,counts=counts,script=pin,exit_code=2,
                mixed_copies_rejected=True,wrong_revision_rejected=True,manager_retry_allowed=False,
                single_leftover_rejected=len(extra),checklist=sheet)


if __name__=='__main__':print(json.dumps(run(),indent=2))
