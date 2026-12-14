"""Two pinned disposable .061 read-only guest fixtures. Never write source or devices."""
import argparse
from hashlib import sha256
from itertools import groupby
from shutil import disk_usage
from struct import pack_into, unpack_from

from av8_layout_control import ROOT, SOURCE, OUT, TARGET, PyFatFS

DEST = ROOT/'accel9'
FAT = (2048+3072)*512
SIZE = 4608*512
DATA = FAT+2*SIZE
LIMIT = 512002
BASES = [(SOURCE, '65133ab6bca9e79794194a72c58d3ba59d86897538ec87db8b71ae9634885c29', 'rb-only.img'),
         (OUT, '864ca9631144883d3c4210e7524407dc0ac7739cf1bdaa036097c2a973cec814', 'rb-scattered.img')]


def offset(c):
    return DATA+(c-2)*512


def lengths(seq):
    return [sum(1 for _ in group) for _, group in groupby(enumerate(seq),lambda pair: pair[1]-pair[0])]


def inspect(path, raw):
    assert len(raw)==offset(LIMIT)
    assert raw[FAT:FAT+SIZE]==raw[FAT+SIZE:DATA]
    files,chains,owned = {},{},set()
    with PyFatFS(str(path), read_only=True, offset=1048576) as fs:
        def walk(name, head):
            chain = []
            while head:
                assert 2<=head<LIMIT and head not in owned
                owned.add(head)
                chain.append(head)
                head = unpack_from('<I',raw,FAT+4*head)[0]&0xfffffff
                if head>=0xffffff8:
                    break
                assert head
            chains[name] = chain
        walk('/',2)
        for name in fs.walk.dirs():
            walk(name,fs._get_dir_entry(name).get_cluster())
        for name in fs.walk.files():
            entry = fs._get_dir_entry(name)
            walk(name,entry.get_cluster())
            assert len(chains[name])==(entry.filesize+511)//512
            content = fs.readbytes(name)
            assert len(content)==entry.filesize
            files[name] = sha256(content).hexdigest()
    assert len(files)==123
    assert owned=={c for c in range(2,LIMIT) if unpack_from('<I',raw,FAT+c*4)[0]&0xfffffff}
    return files,chains,owned


def build(check):
    if not __debug__ or DEST.resolve()!=DEST or not DEST.is_dir():
        raise ValueError('Requires assertions and the disposable emulator workspace')
    if not check and disk_usage(DEST).free < 9*1024**3:
        raise ValueError('Keep at least 8 GiB spare')
    ref = None
    for source,digest,name in BASES:
        dest = DEST/name
        assert source.is_file() and source.resolve()==source
        raw = source.read_bytes()
        assert sha256(raw).hexdigest()==digest
        files,chains,owned = inspect(source,raw)
        old = chains[TARGET]
        if source==SOURCE:
            ref = files
            segments = lengths(old)
            assert len(segments)==17
            new = list(range(old[0],old[0]+len(old)))
            assert new[-1]<LIMIT and not set(new).intersection(owned.difference(old))
        else:
            assert files==ref and len(lengths(old))==1
            # Retain the head and first run. Reverse physical order of the other runs.
            new = old[:segments[0]]
            end = len(old)
            for n in segments[1:]:
                new.extend(old[end-n:end])
                end -= n
            assert set(old)==set(new) and lengths(new)==segments
        assert new[0]==old[0] and len(new)==len(set(new))==len(old)
        out = bytearray(raw)
        for c in set(old).difference(new):
            pack_into('<I',out,FAT+4*c,0)
            out[offset(c):offset(c)+512] = bytes(512)
        eoc = unpack_from('<I',raw,FAT+4*old[-1])[0]
        for src,dst,nxt in zip(old,new,new[1:]+[eoc]):
            out[offset(dst):offset(dst)+512] = raw[offset(src):offset(src)+512]
            pack_into('<I',out,FAT+4*dst,nxt)
        out[FAT+SIZE:DATA] = out[FAT:FAT+SIZE]
        assert out[:FAT]==raw[:FAT]
        if not check:
            with dest.open('xb') as stream:
                assert stream.write(out)==len(out)
        assert dest.is_file() and dest.resolve()==dest
        blob = dest.read_bytes()
        assert blob==out
        final,paths,used = inspect(dest,blob)
        chains[TARGET] = new
        assert final==files and paths==chains and len(used)==len(owned)
        assert sha256(source.read_bytes()).hexdigest()==digest
        print(name,sha256(blob).hexdigest(),len(files),len(paths),len(used),
              files[TARGET],lengths(new),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true',help='Only validate previously created images')
    build(parser.parse_args().check)
