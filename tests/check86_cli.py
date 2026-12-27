"""Windows end-to-end checks of the operator commands with temporary synthetic evidence.

No media or real Gate log. The template must be generated beforehand on the development PC.
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from oasis86_offline import WORK,verify
from oasis86_visit import template,PHASE
from test_oasis86_visit import fixture,LOG


def main():
    tag='Field86ready'
    count=verify(tag)
    root=WORK/'astra86'
    shell=shutil.which('pwsh.exe')
    if not shell or not __debug__:
        raise ValueError('requires PowerShell 7 with enabled PC checks')
    # Only invoke the verified local script, never anything from a supplied path.
    command=[shell,'-NoProfile','-File',str(root/tag/'Review-OASIS86.ps1')]
    with tempfile.TemporaryDirectory(prefix='synthetic86-',dir=root) as folder:
        data=Path(folder)
        forms=data/'forms'
        forms.mkdir()
        for hour,phase in enumerate(PHASE,1):
            raw=fixture(phase).replace(b'hour=1 ',('hour=%d '%hour).encode())
            for key in 'AB':
                dest=data/phase/key
                dest.mkdir(parents=True)
                (dest/LOG).write_bytes(raw)
            doc=template(phase)
            doc['model']='GD13MY.KOR.SOP.00.061'
            doc['observations']=dict.fromkeys(doc['observations'],'PASS')
            (forms/(phase+'.json')).write_bytes(json.dumps(doc).encode())

        def expect(code,key):
            run=subprocess.run([*command,'-Stage','chain','-Copies',str(data),'-Sheet',str(forms),
                                '-Brief'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                timeout=90,check=False)
            assert run.returncode==code,(run.returncode,run.stderr[-256:])
            assert ('PC reference files verified %d'%count).encode() in run.stdout
            assert ('['+key+']').encode() in run.stdout,key
            print('synthetic chain',key,code,flush=True)

        expect(2,'check_benchmarks_and_physical_evidence')
        last=forms/'return-post.json'
        doc=json.loads(last.read_bytes())
        doc['observations']['paired_devices']='FAIL'
        last.write_bytes(json.dumps(doc).encode())
        expect(3,'paired_devices_FAIL')
        (forms/'install-post.json').write_bytes(last.read_bytes())
        expect(3,'worksheet_invalid')


if __name__=='__main__':
    main()
