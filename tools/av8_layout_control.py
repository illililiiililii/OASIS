"""One pinned offline RC5 FAT32 emulator fixture. No in-place or device writes."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from, pack_into
from pyfatfs.PyFatFS import PyFatFS

ROOT = Path('D:/GD13MY-Dev-Interim/Workspace')
SOURCE = ROOT/'rc5/candidate.img'
OUT = ROOT/'accel8/layout-control.img'
TARGET = '/Application/Av/RBMedia_lit.gcf'


def inspect(path):
    with PyFatFS(str(path), read_only=True, offset=1048576) as fs:
        def chain(p):
            head = fs.fs.root_dir.get_entry(p.lstrip('/')).get_cluster()
            return list(fs.fs.get_cluster_chain(head))
        dirs = set(fs.fs.get_cluster_chain(2))
        for p in fs.walk.dirs():
            dirs.update(chain(p))
        files = {p:sha256(fs.readbytes(p)).digest() for p in fs.walk.files()}
        return dirs, files, chain(TARGET)


if __name__ == '__main__':
    if not __debug__ or not SOURCE.is_file() or OUT.parent.resolve() != OUT.parent:
        raise ValueError('Requires the disposable Windows test workspace')
    raw = SOURCE.read_bytes()
    assert sha256(raw).hexdigest() == '65133ab6bca9e79794194a72c58d3ba59d86897538ec87db8b71ae9634885c29'
    dirs, files, old = inspect(SOURCE)
    new = list(range(14812,167579))
    assert len(old) == len(new) == len(set(old))
    a,b = set(old),set(new)
    move = dict(zip(old,new))
    move.update(zip(sorted(b-a), sorted(a-b)))
    assert set(move) == set(move.values()) and not dirs.intersection(move)
    out = bytearray(raw)
    fat = (2048+3072)*512
    size = 4608*512
    assert raw[fat:fat+size] == raw[fat+size:fat+2*size]
    def offset(c):
        return fat+2*size+(c-2)*512
    for src,dst in move.items():
        out[offset(dst):offset(dst)+512] = raw[offset(src):offset(src)+512]
    for c in range(2,524288-3072-9216+2):
        nxt, = unpack_from('<I',raw,fat+4*c)
        if c in move or nxt in move:
            assert nxt < 0x10000000
            pack_into('<I',out,fat+4*move.get(c,c),move.get(nxt,nxt))
    out[fat+size:fat+2*size] = out[fat:fat+size]
    for c in dirs:
        for pos in range(offset(c),offset(c)+512,32):
            if raw[pos] in (0,229) or raw[pos+11] == 15:
                continue
            head = unpack_from('<H',raw,pos+20)[0]*65536+unpack_from('<H',raw,pos+26)[0]
            if head in move:
                pack_into('<H',out,pos+20,move[head]>>16)
                pack_into('<H',out,pos+26,move[head]&65535)
    assert out[:fat] == raw[:fat]
    with OUT.open('xb') as f:
        f.write(out)
    assert inspect(OUT) == (dirs,files,new)
    print(len(files),len(move),sha256(out).hexdigest())
