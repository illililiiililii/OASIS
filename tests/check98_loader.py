"""Immutable .061 GCF -> gFile ARM DIB -> private AV89 ARM output.
Only pinned executable inputs in isolated address spaces. No display, installation or vehicle I/O.
"""
import json
from hashlib import sha256
from struct import pack
import zlib

from unicorn.arm_const import UC_ARM_REG_R0
from check89_loader import Reader, DIB, TMP, GFILE, ZLIB, bitmap_layout, resources
from oasis53_arm import stock
from check98_atlas import (Trial, PIN, PACK, MAX, SRC, DST, CRC, INFLATE, GEN,
                           PROTECTED, make, DOC, GUARD)


class Native(Trial):
    def destination(self,p,k):
        return DST<=p<=DST+self.n-k

    def __init__(self,reader,atlas):
        super().__init__()
        self.reader=reader
        self.start,self.size=atlas.start,len(atlas.data)
        self.cpu.mem_write(PACK,atlas.data)
        self.crc_calls=self.decodes=0

    def service(self,cpu,addr,size,unused):
        a,n,p,k=(cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4))
        pool=self.reader.z
        assert not pool.live and not self.reader.taken
        arm,u=pool.a,pool.u
        if addr==CRC:
            assert 0<p<=MAX and any(base<=n<=base+self.n-p for base in (SRC,DST))
            raw=bytes(cpu.mem_read(n,p))
            u.mem_write(DIB,raw)
            result=arm.run('crc32',a,DIB,p)&0xffffffff
            assert result==zlib.crc32(raw,a)
            self.checks+=1
            self.crc_calls+=1
        else:
            assert addr==INFLATE and PACK+self.start<=a<=PACK+self.size-n and 0<n<=MAX
            assert 0<k<=MAX and self.destination(p,k)
            raw=bytes(cpu.mem_read(a,n))
            self.calls+=1
            self.decodes+=1
            if self.fault==('crc_error',self.calls):
                raw=raw[:-1]+bytes([raw[-1]^1])
            u.mem_write(DIB,raw)
            out=DIB+2*MAX
            u.mem_write(out-128,GUARD+bytes(k)+GUARD)
            arm.put(TMP,k)
            rc=arm.run('uncompress',out,TMP,DIB,n)
            assert u.mem_read(out-128,128)==u.mem_read(out+k,128)==GUARD
            if self.fault==('crc_error',self.calls):
                assert rc==-3
                result=0
            else:
                assert rc==0 and arm.get(TMP)==k
                decoded=bytes(u.mem_read(out,k))
                # Independent exact stream consumption check. Only the ARM bytes
                # go to the staging buffer, never the host reference.
                ref=zlib.decompressobj()
                assert ref.decompress(raw,k+1)==decoded and ref.eof and not ref.unused_data
                assert not ref.unconsumed_tail
                cpu.mem_write(p,decoded)
                result=1
            if self.fault==('cancel',self.calls):
                cpu.mem_write(GEN,pack('<I',87))
        assert not pool.live
        cpu.reg_write(UC_ARM_REG_R0,result)


def run(full):
    if not __debug__:
        raise ValueError('full validation required')
    files=stock()
    assert sha256(files['gFile.dll']).hexdigest()==GFILE
    assert sha256(files['zlibce600.dll']).hexdigest()==ZLIB
    before,after,atlas=make()
    assert sha256(atlas.data).hexdigest()==PIN
    reader=Reader(files)
    trial=Native(reader,atlas)
    _,records=resources(before)
    ids=sorted(atlas.pictures,key=lambda k:atlas.pictures[k][1])
    assert len(ids)==646 and not PROTECTED.intersection(ids)
    selected=ids if full else [ids[0],ids[len(ids)//2],ids[-1]]
    pixels=peak=0
    longest=None
    for ident in selected:
        start,record=records[ident]
        lo,hi,*_=bitmap_layout(record,0)
        a,n,*_=atlas.pictures[ident]
        assert (a,n)==(start+lo,hi-lo)
        rc,compression,handle,high=reader.run(before,ident,records[ident])
        assert (rc,compression,handle)==(0,None,1)
        assert not reader.taken and not reader.live
        source=bytes(reader.u.mem_read(DIB,n))
        assert source==before[a:a+n]
        assert trial.call(ident,a,source)==after[a:a+n]
        assert reader.u.mem_read(DIB,n)==source
        if not longest or trial.calls>longest[0]:
            longest=trial.calls,ident,a,source
        peak=max(peak,high)
        pixels+=n
    for ident in (177,178,674):
        start,record=records[ident]
        lo,hi,*_=bitmap_layout(record,0)
        rc,compression,handle,_=reader.run(before,ident,records[ident])
        assert (rc,compression,handle)==(0,None,1)
        src=bytes(reader.u.mem_read(DIB,hi-lo))
        assert src==after[start+lo:start+hi]
        assert trial.call(ident,start+lo,src) is None and trial.calls==trial.checks==0
    calls,ident,a,src=longest
    count=trial.decodes
    checked=trial.crc_calls
    assert calls>=2
    if full:
        assert count==1928 and checked==5236 and pixels==72819484
    for fault in [('cancel',1),('cancel',calls),('crc_error',calls)]:
        assert trial.call(ident,a,src,fault=fault) is None and trial.calls==fault[1]
        assert trial.call(ident,a,src)==after[a:a+len(src)]
    # The original loader can report rc=0 with no valid DIB. Do not display it.
    assert reader.run(before,ident,records[ident],'gdi')[:3]==[0,None,0]
    assert not reader.live and not reader.z.live and not reader.taken
    assert trial.cpu.mem_read(PACK,len(atlas.data))==atlas.data
    return dict(physical=False,virtual_ce=False,full=full,images=len(selected),
                gfile=GFILE,zlib=ZLIB,pack=PIN,pixels_bytes=pixels,crc_calls=checked,
                unpacks=count,protected=[177,178,674],longest=calls,recovered=3,
                null_handle=True,peak_gfile_allocated=peak,peak_zlib_allocated=reader.z.high,
                final_allocations=len(reader.live)+len(reader.z.live))


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['--all']):
        raise ValueError('offline fixture only')
    print(json.dumps(run(bool(sys.argv[1:])),indent=2))
