"""Verified stock GCF and AV99, in isolated ARM memories only. No disk images."""
from hashlib import sha256
from struct import pack
import json
from pathlib import Path

from check98_atlas import Trial, CODE, MSG, PACK, SRC, DST, GEN, GUARD, MAX, PIN, PROTECTED, make
from check98_loader import Native, Reader, DIB, GFILE, ZLIB, stock, resources, bitmap_layout
from check98_fit import reserve, xor
from oasis99_atlas import REF, build, verify, BLOCK, KEEP

PIN99 = 'f919b9a54618f9a82f8536588db5b5b8c27b976d61f068904264ee4891c3f7c5'
TEMP = 0x601000
PROBE = CODE.replace('av98_picture','av99_picture').replace(
    'm[11]);','m[11],(uint32_t *)m[12],m[13]);')


class Linked(Native):
    probe = PROBE

    def __init__(self,reader,data,start):
        Trial.__init__(self,self.probe)
        self.reader = reader
        self.start,self.size = start,len(data)
        self.cpu.mem_write(PACK,data)
        self.cpu.mem_map(TEMP-4096,MAX+8192)
        self.crc_calls = self.decodes = 0

    def destination(self,p,k):
        return p == TEMP or super().destination(p,k)

    def request(self,*args,work=TEMP,available=MAX,**kwargs):
        self.cpu.mem_write(MSG+48,pack('<II',work,available))
        self.cpu.mem_write(TEMP-128,GUARD+bytes(MAX)+GUARD)
        result = self.call(*args,**kwargs)
        assert self.cpu.mem_read(TEMP-128,128) == self.cpu.mem_read(TEMP+MAX,128) == GUARD
        return result


def run():
    if not __debug__:
        raise ValueError('checked offline test required')
    before,after,base = make()
    assert sha256(base.data).hexdigest() == PIN
    data = build(base,xor)
    return review(before,after,base,data,PIN99,2173163,Linked)


def review(before,after,base,data,digest,expected_bytes,consumer):
    if not __debug__ or sha256(base.data).hexdigest()!=PIN:
        raise ValueError('require original verified directory')
    return _review(before,after,base,data,digest,expected_bytes,consumer)


def _review(before,after,base,data,digest,expected_bytes,consumer):
    rows = verify(data,digest,base)
    assert len(data) == expected_bytes and len(rows) == 2618
    files = stock()
    assert sha256(files['gFile.dll']).hexdigest() == GFILE
    assert sha256(files['zlibce600.dll']).hexdigest() == ZLIB
    reader = Reader(files)
    trial = consumer(reader,data,base.start)
    _,records = resources(before)
    assert len(base.pictures) == 646 and not PROTECTED.intersection(base.pictures)
    result = bytearray(before)
    total = peak = linked = extra = 0
    probe = None
    for ident,(a,n,_,_,first) in base.pictures.items():
        start,record = records[ident]
        lo,hi,*_ = bitmap_layout(record,0)
        assert (a,n) == (start+lo,hi-lo)
        rc,compression,handle,high = reader.run(before,ident,records[ident])
        assert (rc,compression,handle) == (0,None,1)
        source = bytes(reader.u.mem_read(DIB,n))
        assert source == before[a:a+n]
        out = trial.request(ident,a,source)
        assert out == after[a:a+n] and reader.u.mem_read(DIB,n) == source
        result[a:a+n] = out
        calls = 0
        for j in range((n+MAX-1)//MAX):
            op = rows[first+j][2]
            if op >= REF:
                if probe is None:
                    probe = (ident,a,source),first+j,calls+1
                linked += 1
                extra += min(MAX,n-j*MAX)
                calls += 1
            calls += int(op != KEEP)
        assert trial.calls == calls and not reader.live and not reader.z.live and not reader.taken
        total += n
        peak = max(peak,high)
    assert result == after and total == 72819484 and trial.crc_calls == 5236
    count = trial.decodes
    assert count == 1928+linked and linked > 0
    for ident in PROTECTED:
        assert trial.request(ident,0,b'xxxx') is None and trial.calls == trial.checks == 0
    args,j,at = probe
    for ptr in (0,PACK,SRC,DST,GEN,TEMP+1,0xfffffffc):
        assert trial.request(*args,work=ptr) is None and not trial.checks and not trial.calls
    for size in (0,MAX-1,MAX+1):
        assert trial.request(*args,available=size) is None and not trial.calls
    for i in (at,at+1):
        for fault in ('cancel','crc_error'):
            assert trial.request(*args,fault=(fault,i)) is None and trial.calls == i
            assert trial.request(*args) == after[args[1]:args[1]+len(args[2])]
    anchor = (rows[j][2]-REF)//2
    for idx,record in ((j,(0,1,REF+2*j)),(j,(0,1,65535)),(anchor,(0,1,KEEP)),
                       (anchor,(0xffffffff,1,0)),(anchor,(0,0,1)),(anchor,(0,1,REF+2*j))):
        pos = base.index+BLOCK.size*idx
        changed = data[:pos]+BLOCK.pack(*record)+data[pos+BLOCK.size:]
        try:
            verify(changed,sha256(changed).hexdigest(),base)
        except ValueError:
            pass
        else:
            raise AssertionError('bad row accepted')
        trial.cpu.mem_write(PACK+pos,BLOCK.pack(*record))
        assert trial.request(*args) is None
        trial.cpu.mem_write(PACK+pos,data[pos:pos+BLOCK.size])
    assert trial.cpu.mem_read(PACK,len(data)) == data
    assert trial.request(*args) == after[args[1]:args[1]+len(args[2])]
    assert not reader.live and not reader.z.live and not reader.taken
    header = Path(__file__).resolve().parents[1]/'src/ce/experiments/atlas98.h'
    return dict(physical=False,installed=False,virtual_ce=False,arm=True,gfile=GFILE,zlib=ZLIB,
                header=sha256(header.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                pack=digest,original=reserve(len(base.data)),linked=reserve(len(data)),
                output=sha256(result).hexdigest(),images=len(base.pictures),bytes_checked=total,
                scratch=MAX,extra_decoded_bytes=extra,extra_calls=linked,total_calls=count,
                source_checks=5236,protected=sorted(PROTECTED),invalid_scratch=10,
                bad_descriptors=6,recovery=4,gfile_peak=peak,zlib_peak=reader.z.high)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
