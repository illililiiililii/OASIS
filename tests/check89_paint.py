"""Build twin AV variants in memory only, for PC .061 rear trials.

The virtual section extension fits the 8 KiB VA gap preceding the import data.
Both controls have the same sizes, virtual addresses, and identical data except
one BL target. No installer or device output.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from subprocess import run,PIPE
import os,struct,pefile
from check89_path import APP,AV
from check89_live import lab,mount,read_files

ENTRY=0xb1000
SITE=0x530cc
API=dict(compatible89=0x818f4,select89=0x815b4,blt89=0x818d4,delete89=0x81764,render89=0x78cb0)
EXTRA=1024


def build():
    if not __debug__:raise ValueError('assertions required')
    gcc=Path(os.environ['GD13MY_HOME_CC'])
    assert gcc.name=='arm-none-eabi-gcc.exe'
    root=lab.WORK/'astra89'
    assert root.is_dir() and root.resolve()==root
    source=Path(__file__).with_name('paint89.S')
    with TemporaryDirectory(dir=root,prefix='blt89-') as tmp:
        e=Path(tmp)/'layer.elf'
        p=e.with_suffix('.bin')
        run([gcc,'-DPC_PAINT_89','-mcpu=arm926ej-s','-marm','-mfloat-abi=soft','-nostdlib',
             '-Wl,-Ttext=0xb1000,-e,paint89',*[f'-Wl,--defsym={k}={v}' for k,v in API.items()],
             source,'-o',e],check=True)
        run([gcc.with_name('arm-none-eabi-objcopy.exe'),'-O','binary','-j','.text',e,p],check=True)
        text=p.read_bytes()
        nm=run([gcc.with_name('arm-none-eabi-nm.exe'),e],stdout=PIPE,text=True,check=True)
    symbols={name:int(value,16) for value,typ,name in (line.split() for line in nm.stdout.splitlines())
              if typ=='T' and name in ('paint89','copy89','copied89','success89','original89')}
    assert len(symbols)==5 and symbols['paint89']==ENTRY and 0<len(text)<=EXTRA
    return text,symbols


def patch(raw,code,direct):
    assert type(direct) is bool and len(raw)==635392 and sha256(raw).hexdigest()==AV
    pe=pefile.PE(data=raw,fast_load=True)
    orig=pe.get_memory_mapped_image()
    opt=pe.OPTIONAL_HEADER
    av,imports=pe.sections[-2:]
    assert opt.ImageBase==0x10000 and opt.CheckSum==0 and opt.SizeOfImage==0xa4000
    assert av.Name==b'.i30av\0\0' and av.SizeOfRawData==8192 and av.Misc_VirtualSize==8022
    assert imports.Name==b'.i30ai\0\0' and imports.SizeOfRawData==1024
    end=imports.PointerToRawData
    assert av.PointerToRawData+av.SizeOfRawData==end==len(raw)-1024
    assert opt.FileAlignment==512 and ENTRY==opt.ImageBase+av.VirtualAddress+av.SizeOfRawData
    assert ENTRY+EXTRA<opt.ImageBase+imports.VirtualAddress
    dst=bytearray(raw[:end]+code.ljust(EXTRA,b'\0')+raw[end:])
    def write(pos,value):
        struct.pack_into('<I',dst,pos,value)
    write(opt.get_field_absolute_offset('SizeOfCode'),opt.SizeOfCode+EXTRA)
    write(av.get_field_absolute_offset('Misc_VirtualSize'),av.SizeOfRawData+EXTRA)
    write(av.get_field_absolute_offset('SizeOfRawData'),av.SizeOfRawData+EXTRA)
    write(imports.get_field_absolute_offset('PointerToRawData'),end+EXTRA)
    offset=pe.get_offset_from_rva(SITE-opt.ImageBase)
    assert raw[offset:offset+4].hex()=='f79600eb'
    if direct:
        write(offset,0xeb000000|((ENTRY-SITE-8)//4))
    out=pefile.PE(data=bytes(dst),fast_load=True)
    mapped=out.get_memory_mapped_image()
    assert len(dst)==len(raw)+EXTRA
    assert out.sections[-1].get_data()==imports.get_data()
    assert mapped[ENTRY-opt.ImageBase:ENTRY-opt.ImageBase+len(code)]==code
    for s in pe.sections:
        p=s.VirtualAddress
        part=bytearray(mapped[p:p+s.SizeOfRawData])
        if p<=SITE-opt.ImageBase<p+s.SizeOfRawData:
            i=SITE-opt.ImageBase-p
            part[i:i+4]=raw[offset:offset+4]
        assert part==orig[p:p+s.SizeOfRawData]
    return bytes(dst)



DIGEST=('85aed185c275e6f38b1da44c3a7d0979950eda2bed77a7a22db46fcfeda5bc9a',
        '4bd3faf770c0e9811a5521196d5f431bc0fd4d0bc1d8ec474736384b731a845f')


def trial(image,parts,sectors,app,direct):
    # Never open a block device or a file for writing. Substitute cluster
    # contents only in the existing validated PC journal dictionary.
    from check89_layout import describe,Partition,END,DATA,allocation_stats
    from check89_live import v
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay) or type(direct) is not bool:
        raise ValueError('require PC overlay')
    lo,hi=parts[0]['lba']
    assert lo==lab.DISK_START_LBA+2048 and hi-lo+1==524288 and app[APP].hex()==AV
    delta=sectors.copy()
    vol=Partition(image,(lo,hi),delta,True)
    sec=vol.sector
    assert struct.unpack_from('<HBHB',sec(lo),11)==(512,1,3072,2)
    assert struct.unpack_from('<I',sec(lo),36)[0]==4608
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==app
        original_rb=describe(fs)[0]
        filename,=[f for f in fs.walk.files() if f.casefold()==APP]
        raw=fs.readbytes(filename)
        item=fs._get_dir_entry(filename)
        parent=fs._get_dir_entry(filename.rsplit('/',1)[0])
        record=bytes(item)[-32:]
        folder=list(fs.fs.get_cluster_chain(parent.get_cluster()))
        chain=list(fs.fs.get_cluster_chain(item.get_cluster()))
        assert len(chain)==len(set(chain))==len(raw)//512
        extra=next(i for i in range(END-2,2,-1) if fs.fs.fat[i]==fs.fs.fat[i+1]==0)
    code,symbols=build()
    binary=patch(raw,code,direct)
    assert sha256(binary).hexdigest()==DIGEST[direct]
    def data(c):
        assert 2<=c<END
        return lo+DATA+c-2
    def write(lba,offset,blob):
        assert lo<=lba<=hi and 0<=offset<=512-len(blob)
        b=bytearray(sec(lba))
        b[offset:offset+len(blob)]=blob
        delta[lba]=bytes(b)
    where,=[(data(c),i) for c in folder for i in range(0,512,32) if sec(data(c))[i:i+32]==record]
    write(where[0],where[1]+28,struct.pack('<I',len(binary)))
    for c,next_cluster in ((chain[-1],extra),(extra,extra+1),(extra+1,0xfffffff)):
        for start in (3072,7680):
            lba=lo+start+c//128
            k=c%128*4
            old=struct.unpack_from('<I',sec(lba),k)[0]
            assert (0xffffff8<=old<=0xfffffff if c==chain[-1] else old==0)
            write(lba,k,struct.pack('<I',next_cluster))
    chain.extend((extra,extra+1))
    assert len(chain)*512==len(binary)
    for i,c in enumerate(chain):
        s=binary[512*i:512*i+512]
        if s!=sec(data(c)):write(data(c),0,s)
    # Only adjust finite FSInfo hints. Never turn an unknown count into a guess.
    for rel in (1,7):
        head=sec(lo+rel)
        if head[:4]==b'RRaA' and head[484:488]==b'rrAa':
            free,nxt=struct.unpack_from('<II',head,488)
            if free!=0xffffffff:
                assert free>=2
                write(lo+rel,488,struct.pack('<I',free-2))
            if nxt in (extra,extra+1):write(lo+rel,492,b'\xff'*4)
    target=app|{APP:bytes.fromhex(DIGEST[direct])}
    with mount(image,parts,delta,0) as fs:
        assert read_files(fs)==target and describe(fs)[0]==original_rb
        assert list(fs.fs.get_cluster_chain(fs._get_dir_entry(filename).get_cluster()))==chain
    disk=b''.join(sec(i) for i in range(lo,hi+1))
    assert disk[3072*512:7680*512]==disk[7680*512:12288*512]
    stats=allocation_stats(disk,END-2)
    assert not stats['unowned'] and not stats['bad']
    proof=dict(pc_only=True,mode='direct' if direct else 'control',program=DIGEST[direct],
               text=sha256(code).hexdigest(),symbols=symbols,extension=extra,
               site=SITE,call_sector=data(chain[271564//512]),sectors=len(chain),
               fat=sha256(disk[3072*512:7680*512]).hexdigest())
    return delta,proof,target

def pair():
    from check89_live import chain,read_sectors,v,ExitStack
    js,app=chain('select89')
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,js)
        a,ctrl,_=trial(image,parts,sectors,app,False)
        b,one,_=trial(image,parts,sectors,app,True)
        assert ctrl['fat']==one['fat'] and a.keys()==b.keys()
        assert [i for i in a if a[i]!=b[i]]==[ctrl['call_sector']]
        sector=ctrl['call_sector']
        offsets=[i for i,(x,y) in enumerate(zip(a[sector],b[sector])) if x!=y]
        assert offsets==[271564%512+i for i in range(3)]
        return dict(physical=False,control=ctrl,direct=one,changed_sector=sector,
                    offsets=offsets,application_count=len(app))


if __name__=='__main__':
    import json
    from check89_camera import DOC
    summary=pair()
    path=DOC/'oasis89'/'paint89-twins.json'
    body=(json.dumps(summary,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==body
    else:
        with path.open('xb') as f:f.write(body)
    print(sha256(body).hexdigest(),summary['changed_sector'],summary['offsets'])
