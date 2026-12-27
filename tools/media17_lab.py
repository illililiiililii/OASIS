"""OASIS. Build only a private WinCE application volume for Home controls."""
import argparse
import os
import hashlib
from pathlib import Path
import shutil
from ce9_stage_probe import PyFatFS,fat32_inventory,verify_allocation
import mmap
from build_gd13my_home_trial import AV_EXE,NAVI_EXE,patch_av,patch_navigation,center_map_clock,patch_bluetooth_lab
from reflow_gd13my_av_layout import reflow_radio, reflow_radio_grid
from reflow_gd13my_settings import ARCHIVE_NAMES,HOME_SOURCE_SHA,app_files
from inspect_ce_pe import rom_exports

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent/'Workspace'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(path):
    with path.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as m:
        with memoryview(m)[1048576:] as raw:
            meta=fat32_inventory(raw,2048)
            assert meta['fats_equal']
    with PyFatFS(str(path),offset=1048576,read_only=True) as fs:
        paths=list(fs.walk.files('/'))
        verify_allocation(fs,paths,meta['data_clusters'])
        return {p:sha(fs.readbytes(p)) for p in paths}


def build(*, bluetooth=False, home54=False, home55=False, native55=False, home56=False, home58=False, home59=False, home60=False, home61=False, home62=False, home63=False, map64=False, map65=False):
    navigation85=map65
    bt85=map65 in (35,36,37,38,39,40,41,42,43,44,45)
    if bt85:
        if not (bluetooth and home63):
            raise ValueError('BT85 requires the enhanced offline home')
        map65=34
    base=ROOT/'build/native-faces-lcd/app/GD13MY'
    pair=tuple((base/n).read_bytes() for n in ARCHIVE_NAMES)
    assert tuple(map(sha,pair))==HOME_SOURCE_SHA
    files=dict(app_files(*pair))
    cc=Path(os.environ['GD13MY_HOME_CC'])
    exp=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    updates = {NAVI_EXE:center_map_clock(patch_navigation(files[NAVI_EXE],cc,exp,native_clock=True,home54=home54,home55=home55,native55=native55,home56=home56,home58=home58,home59=home59,home60=home60,home61=home61,home62=home62,home63=home63,map64=map64,map65=37 if navigation85==38 else navigation85 if navigation85 in (36,37,39,40,41,42,43,44,45) else 25 if map65==27 else 31 if map65 in (33,34) else map65)),
            AV_EXE:reflow_radio(patch_av(files[AV_EXE],cc,exp,media_lab=True,bt_lab=bluetooth,open79=map65 in (20,21,22,23,24,25,26,27,28,29,30,31,32,33,34),intent83=map65 in (30,31,32,33,34),recheck83=map65 in (31,32,33,34),guard84=map65 in (33,34),media85=map65==34,paint80=map65==21,rear81=map65==27 or navigation85 in (38,39,40,41,42,43,44,45)))}
    if home54:
        # A009 AV resources expect two rows of three preset controls.
        updates[AV_EXE] = reflow_radio_grid(updates[AV_EXE])
    if bluetooth:
        path = '/Application/BT/btHAbigP.exe'
        updates[path] = patch_bluetooth_lab(files[path],cc,exp,bt61=home61,bt85=bt85)
    return updates


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bluetooth',action='store_true',help='Include experimental .061 Bluetooth owner')
    args = parser.parse_args()
    if not __debug__ or shutil.disk_usage(WORK).free<10*1024**3:
        raise RuntimeError('lab preconditions')
    old=WORK/'rc5/candidate.img'
    dest=WORK/'oasis17'/('bt-lab.img' if args.bluetooth else 'media-lab.img')
    assert not dest.exists()
    with old.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='65133ab6bca9e79794194a72c58d3ba59d86897538ec87db8b71ae9634885c29'
    ref=inspect(old)
    assert len(ref)==123
    updates=build(bluetooth=args.bluetooth)
    for name,body in updates.items():
        print(name,ref[name],sha(body),len(body))
    with dest.open('xb') as target,old.open('rb') as source:
        shutil.copyfileobj(source,target)
    with PyFatFS(str(dest),offset=1048576,preserve_case=True) as fs:
        for name,body in updates.items():
            fs.remove(name)
            fs.writebytes(name,body)
            ref[name]=sha(body)
    assert inspect(dest)==ref
    with dest.open('rb') as f:
        print(hashlib.file_digest(f,'sha256').hexdigest())
