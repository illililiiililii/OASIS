"""OASIS private emulator fixture. No credential export or device writes."""
from pathlib import Path
import shutil,hashlib,mmap
from ce9_stage_probe import PyFatFS,fat32_inventory,verify_allocation
base=Path(__file__).resolve().parents[2]/'Workspace/accel11-usb'
src=base/'contiguous'
folder=base/'return16'
dest=folder/'phone.img'
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def check(path):
    with path.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as m:
        with memoryview(m)[1048576:] as raw:
            meta=fat32_inventory(raw,2048)
            assert meta['fats_equal']
    with PyFatFS(str(path),offset=1048576,read_only=True) as fs:
        paths=list(fs.walk.files('/'))
        verify_allocation(fs,paths,meta['data_clusters'])
        return {p.casefold():hashlib.sha256(fs.readbytes(p)).hexdigest() for p in paths}
if not __debug__:
    raise ValueError('Assertions required')
assert not (folder/'phone.sha').exists() and shutil.disk_usage(folder).free>9*1024**3
assert digest(src/'phone.img')=='a3628e5840215b24ce104cd932ded76ae2eda59ea7439144583db6eb10754a06'
initial=check(src/'phone.img')
dll=folder/'isolated-field-diagnostic-batch/i30usb.dll'
assert digest(dll)=='8597494d498ff6da99d50bcd3c08b275678e88d3b9ff4634b61e2beb8acbca13'
target='/Application/NAVI/i30usb.dll'
assert len(initial)==128 and target.casefold() in initial
with dest.open('xb') as f,(src/'phone.img').open('rb') as a:
    shutil.copyfileobj(a,f)
with PyFatFS(str(dest),offset=1048576,preserve_case=True) as fs:
    fs.remove(target)
    fs.writebytes(target,dll.read_bytes())
initial[target.casefold()]=digest(dll)
assert check(dest)==initial
print(len(initial),digest(dest))
(folder/'phone.sha').write_text(digest(dest))
template=base.parent/'ti15/phone15.ps1'
settings=src/'rc-settings.py'
assert digest(template)=='6fe673f7354c82f762ba35928516789d348e1e5ee1c63a4da53f7b60caf5cf12'
assert digest(settings)=='433e635c742bc344b48d2b9696f5f9076edecdfc7e3d3542d39add3a05c79ac1'
with (folder/'rc-settings.py').open('xb') as f:
    f.write(settings.read_bytes())
launcher=template.read_text(encoding='utf-8-sig').replace('/contiguous/','/return16/')
assert launcher.count('/return16/')==4
launcher=launcher.replace('@("$r/Repo/tools/sps15.py"','@("$r/Repo/tools/phone16.py","$r/Repo/tools/sps15.py"')
assert launcher.count('tools/phone16.py')==1
with (folder/'phone16.ps1').open('x',encoding='utf-8-sig') as f:
    f.write(launcher)
