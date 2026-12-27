"""Reopen the stock Explorer run's virtual FAT, not the sparse USB traffic dump."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json
import re

from pyfatfs.PyFatFS import PyFatBytesIOFS
from gd13my_usb_32k import BenchUsb, staged_usb_32k
from verify_gd13my_oem_media import read_partition_journal
from oasis54_home import lab
from oasis86_bench import review
from oasis86_visit import assess


class Replay(BenchUsb):
    def read(self,size=-1):
        at=self.tell()
        buf=bytearray(super().read(size))
        end=at+len(buf)
        for sector in range(at//512,(end+511)//512):
            data=self.delta.get(sector)
            if data is not None:
                start=sector*512
                a=max(start,at)
                b=min(end,start+512)
                buf[a-at:b-at]=data[a-start:b-start]
        return bytes(buf)


def reopen(folder):
    with ExitStack() as stack:
        manifest=json.loads((folder/'manifest.json').read_bytes())['files']
        prop,=[p for p in manifest if p.endswith('.log')]
        disk=stack.enter_context((lab.BUILD/'oem-full-execution/stock-usb.img').open('rb'))
        model,settings=staged_usb_32k(disk,folder,stack)
        base=settings['partition_start_lba']*512
        view=Replay(disk,model.metadata,model.extents)
        delta=view.delta=read_partition_journal(folder/'usb.bin',base//512,view.size//512-1)
        if not delta:
            raise ValueError('no output')
        view.seek(base)
        bp=view.read(512)
        reserved=unpack_from('<H',bp,14)[0]
        fat=unpack_from('<I',bp,36)[0]
        first=base//512+reserved+2*fat
        if bp[16]!=2 or bp[13]!=64 or reserved!=32 or not fat or min(delta)<first:
            raise ValueError('unexpected FAT or metadata write')
        with PyFatBytesIOFS(view,offset=base) as fs:
            files={name.lstrip('/').casefold():name for name in fs.walk.files('/')}
            if files.keys()!=manifest.keys():
                raise ValueError('USB inventory changed')
            for key,path in files.items():
                with fs.openbin(path,'r') as f:
                    data=f.read()
                if key!=prop:
                    if sha256(data).hexdigest()!=manifest[key]['sha256']:
                        raise ValueError('non-log byte mismatch')
                    continue
                content=data
                start=fs.fs.get_data_cluster_address(fs._get_dir_entry(path).get_cluster())//512+base//512
                parent=fs._get_dir_entry(path.rsplit('/',1)[0])
                parent_first=fs.fs.get_data_cluster_address(parent.get_cluster())//512+base//512
        observed,=folder.glob('*.usb')
        if (not 0<len(content)<=32768 or observed.stem!=str(start)
                or observed.read_bytes()!=content):
            raise ValueError('stream dump differs from persisted log')
        sectors=set(range(start,start+(len(content)+511)//512))
        # Current single-folder FAT32 fixture has one 32KiB directory cluster.
        # Bound all other writes to the proved parent directory sector.
        if not sectors<=delta.keys() or len(delta.keys()-sectors)!=1:
            raise ValueError('unexpected writes outside LOG')
        directory,=delta.keys()-sectors
        if directory!=parent_first:
            raise ValueError('not the log directory sector')
        return Path(prop).name,content,dict(start=start,parent=directory,changed=len(delta),
                    log_bytes=len(content),sha256=sha256(content).hexdigest())


def trial(tag):
    if not __debug__ or not re.fullmatch('stock86[a-z0-9]+',tag):
        raise ValueError('expected one PC trial')
    folder=lab.WORK/'astra62'/tag
    name,data,info=reopen(folder)
    copy=lab.WORK/'astra86/model'/tag
    copy.mkdir()
    # Read each copy through a separate, freshly mounted read-only FAT instance.
    for p in ('A','B'):
        if p=='B' and (name,data,info)!=reopen(folder):
            raise ValueError('nonrepeatable mount')
        (copy/p).mkdir()
        with (copy/p/name).open('xb') as f:
            if f.write(data)!=len(data):
                raise OSError('short write')
    if name=='gate0_probe.log':
        a=assess(copy,'install-pre')
        info.update(decision=a['decision'],blockers=a.get('blockers'),verified=a.get('verified'))
    else:
        info['bench']=review({'sw_decode_bench.log':'SW','aac_decode_bench.log':'AAC'}[name],copy)['result']
    return info


if __name__=='__main__':
    import sys
    print(json.dumps(trial(sys.argv[1]),indent=2))
