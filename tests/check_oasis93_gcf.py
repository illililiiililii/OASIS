"""Exercise .061 ARM gFile and zlib on the actual R15 streams, without a vehicle."""
import json
from hashlib import sha256
from struct import unpack_from
from check89_loader import Reader,GFILE,HMI,ZLIB,index_layout,bitmap_layout
from oasis53_arm import stock
from check_oasis93_stage import UP,PINS,read
from check_oasis93_side import TARGET,ATLAS,SIDE,R14,record,folder,app_files,PRIORITY,PROTECTED


def item(data,index,head,i):
    a = head+unpack_from('<I',data,index+20*i+16)[0]
    b = a+7+unpack_from('<I',data,a+3)[0]
    assert head<=a<b<=len(data)
    return a,data[a:b]


def check():
    if not __debug__:
        raise ValueError('require checked ARM model')
    libs=stock()
    for name,pin in [('HMI.dll',HMI),('gFile.dll',GFILE),('zlibce600.dll',ZLIB)]:
        assert sha256(libs[name]).hexdigest()==pin
    reader=Reader(libs)
    old_pair=read(folder('enhanced',R14)/'USB/GD13MY',tuple(record('enhanced',R14)['archive']))
    before={k.casefold():v for k,v in app_files(*old_pair) if k.casefold() in (ATLAS,TARGET)}
    now={k.casefold():v for k,v in app_files(*read(UP/'USB/GD13MY',PINS[0])) if k.casefold() in (ATLAS,SIDE)}
    result={}
    for label,k,orig,native in [('nav',ATLAS,ATLAS,100),('av',SIDE,TARGET,585)]:
        src,raw=now[k],before[orig]
        ix,n,head,shots=index_layout(src)
        assert index_layout(raw)==(ix,n,head,shots)
        selected={}
        for i in range(n):
            a,encoded=item(src,ix,head,i)
            old=item(raw,ix,head,i)
            assert src[ix+20*i:ix+20*i+16]==raw[ix+20*i:ix+20*i+16]
            if encoded[:3]==b'RC\x08':
                selected.setdefault(a,(i,old))
            else:
                assert encoded==old[1]
            if k==SIDE and i in PROTECTED.union(PRIORITY):
                assert encoded==old[1]
                if i in PRIORITY:
                    assert a==old[0]
        assert len(selected)==native
        print('ARM',label,len(selected),flush=True)
        peaks=[]
        for i,old in selected.values():
            bitmap_layout(old[1],0)
            r=reader.run(src,i,old)
            assert r[:3]==[0,0,1] and not reader.live and not reader.z.live
            peaks.append(r[-1])
        i,old=max(selected.values(),key=lambda x:len(x[1][1]))
        faults={name:reader.run(src,i,old,name) for name in ('crc','short','oom','gdi')}
        assert all(faults[f][0]==-6 for f in ('crc','short','oom'))
        assert faults['gdi'][0]==0 and not faults['gdi'][2]
        result[label]=dict(records=n,arm_checked=len(peaks),max_live=max(peaks),fault_id=i,
                           faults=faults,bytes=len(src),sha256=sha256(src).hexdigest())
    return dict(version='A011-R15',physical=False,release=False,arm=result,
                gfile=GFILE,zlib=ZLIB,zlib_high=reader.z.high,gdi_simulated=True)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
