"""Adversarial Windows share tests on disposable files, never installation media."""
import argparse
from hashlib import sha256
import json
import mmap
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import types


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--commit',default='8058727',help='Pinned git revision to test')
    args=p.parse_args()
    sys.path.insert(0,str(args.astra_repo/'tools'))
    code=subprocess.check_output(['git','-C',str(args.astra_repo),'show',args.commit+':tools/av11_bind.py'])
    mod=types.ModuleType('av11_bind_pinned')
    exec(compile(code,args.commit+':tools/av11_bind.py','exec'),mod.__dict__)
    cases=[]
    with TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        directory=root/'USB'
        directory.mkdir()
        file=directory/'APP.hdr'
        file.write_bytes(b'abc')
        manifest=root/'manifest.json'
        manifest.write_text(json.dumps({'files': {'app.hdr':{'bytes':3,'sha256':sha256(b'abc').hexdigest()}}}))
        pin=sha256(manifest.read_bytes()).hexdigest()
        try:
            with mod.bind(root,pin):
                transient=directory/'temporary.dat'
                transient.write_bytes(b'x')
                transient.unlink()
            cases.append({'case':'transient_add_remove','accepted':True})
        except Exception as e:
            cases.append({'case':'transient_add_remove','accepted':False,'error':f'{type(e).__name__}: {e}'})
        file.write_bytes(b'abc')
        with file.open('r+b') as stream:
            view=mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_WRITE)
        try:
            try:
                with mod.bind(root,pin):
                    view[0:1]=b'Z'
                    view.flush()
                cases.append({'case':'preexisting_writable_mapping','accepted':True,
                              'bytes_after':file.read_bytes().decode('ascii')})
            except Exception as e:
                cases.append({'case':'preexisting_writable_mapping','accepted':False,
                              'error':f'{type(e).__name__}: {e}'})
        finally:
            view.close()
    with args.output.open('x',encoding='utf-8') as f:
        json.dump({'scope':'synthetic Windows directory; no device or OEM install','cases':cases},f,indent=2);f.write('\n')


if __name__=='__main__': main()
