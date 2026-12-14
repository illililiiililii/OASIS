"""Independent synthetic raw FAT tests against the pinned 43a0f44 auditor."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch


def fixture(link=0x0fffffff, size=1):
    data = bytearray(6 * 512)
    struct.pack_into('<HBHB',data,11,512,1,1,2)
    struct.pack_into('<I4xI',data,36,1,2)
    for offset in (512,1024):
        struct.pack_into('<III',data,offset+8,0x0fffffff,link,0x0fffffff)
    data[1536:1547] = b'FILE    BIN'
    struct.pack_into('<HI',data,1536+26,3,size)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0,str(args.astra_repo/'tools'))
    code = subprocess.check_output(['git','-C',str(args.astra_repo),'show',
                                    '43a0f44:tools/audit_gd13my_oem_app.py'])
    auditor = types.ModuleType('auditor43')
    exec(compile(code,'43a0f44:tools/audit_gd13my_oem_app.py','exec'),auditor.__dict__)
    cases = []
    def run(name, raw, expected, clusters=3):
        try:
            value = auditor.verify_raw_chains(raw,clusters)
            accepted, detail = True, value
        except Exception as e:
            accepted, detail = False, f'{type(e).__name__}: {e}'
        cases.append({'case':name,'expected_accept':expected,'accepted':accepted,'detail':detail})
        if accepted != expected:
            raise AssertionError(cases[-1])
    for high in (0,0xa0000000,0xf0000000):
        for low in range(0x0ffffff0,0x10000000):
            run(f'eoc_{high|low:08x}',fixture(high|low),low>=0x0ffffff8)
    run('short_chain',fixture(size=513),False)
    run('excess_chain',fixture(link=4,size=1),False)
    run('valid_two_clusters',fixture(link=4,size=513),True)
    run('outside_table',fixture(link=0x00fffffe),False)
    run('cycle',fixture(link=3),False)
    duplicate=fixture()
    duplicate[1568:1579]=b'OTHER   BIN'
    struct.pack_into('<HI',duplicate,1568+26,3,1)
    run('shared_file_cluster',duplicate,False)
    cyclic_dir=fixture()
    cyclic_dir[1536+11]=0x10
    struct.pack_into('<I',cyclic_dir,1536+28,0)
    cyclic_dir[2048:2080]=cyclic_dir[1536:1568]
    run('directory_cycle',cyclic_dir,False)
    from pyfatfs.PyFat import PyFat
    def allocation(values, heads):
        disk=PyFat()
        disk.initialized, disk.fat_type, disk.fat = True,PyFat.FAT_TYPE_FAT32,values
        def entry(c): return types.SimpleNamespace(get_cluster=lambda:c,filesize=1,is_directory=lambda:False)
        disk.root_dir=entry(2)
        fs=types.SimpleNamespace(fs=disk,walk=types.SimpleNamespace(dirs=lambda _:[]),
                                 _get_dir_entry=lambda path:entry(heads[path]))
        try: return auditor.verify_allocation(fs,list(heads),len(values)-2)
        finally: disk.initialized=False
    for label, values, heads in (
        ('unowned_cluster',[0,0,0xfffffff,0xfffffff,0xfffffff],{'/a':3}),
        ('duplicate_owner',[0,0,0xfffffff,0xfffffff],{'/a':3,'/b':3})):
        try:
            result=allocation(values,heads)
            cases.append({'case':label,'expected_accept':False,'accepted':True,'detail':result})
            raise AssertionError(cases[-1])
        except ValueError as exc:
            cases.append({'case':label,'expected_accept':False,'accepted':False,'detail':str(exc)})
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/'media').write_bytes(bytes(512))
        (root/'disk').write_bytes(bytes(512))
        class Broken:
            mode='short'
            def __init__(self,*_): pass
            def seek(self,*_): pass
            def read(self,*_):
                if self.mode=='error': raise OSError('injected error')
                return b''
        with patch.object(auditor,'ARCHIVE_NAMES',()), patch.object(auditor,'app_files',lambda *_:[]), \
             patch.object(auditor,'disk_partition_ranges',lambda _:[{'index':0,'lba':(2048,2048)}]), \
             patch.object(auditor,'AppPartitionOverlay',Broken), patch.object(auditor,'DISK_START_LBA',2048):
            for mode in ('short','error'):
                Broken.mode=mode
                try:
                    auditor.audit(root/'media',root/'disk',root,[])
                    raise AssertionError('read failure incorrectly accepted')
                except (ValueError,OSError) as exc:
                    cases.append({'case':'read_'+mode,'expected_accept':False,'accepted':False,
                                  'detail':f'{type(exc).__name__}: {exc}'})
    with args.output.open('x',encoding='utf-8') as f:
        json.dump({'commit':'43a0f44','cases':cases},f,indent=2); f.write('\n')


if __name__ == '__main__': main()
