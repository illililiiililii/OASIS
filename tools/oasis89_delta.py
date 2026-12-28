"""PC-only minimal APP fixture for a known-good .061 snapshot. No device or path argument."""
from hashlib import md5, sha256
from struct import pack_into, unpack_from
import json
import zlib
from av10_keep import read_members
from build_gd13my_app_archive import descriptor
from oasis88_package import (HOME, OEM, PINS, OFFICIAL, OWNED, ARCHIVE_NAMES, TARGET,
                             directory, digest, app_files, hashes, load, read, disk_usage,
                             check_ini, stage_install, verify_copy, inventory, derive)
from oasis89_basic import stock_consent, BACKGROUND, MANAGER

COMPACT='da5fd728214f8297e30243b04c3f10940aa5e6fb48ad00c0e9fada6c5e886e33'
BASE89 = ('d4ea45c329c9a36e561ff017a4640581eec27372095c4de8989f5f27da6c69ed',
          'd0348de81af3e7621d44acf0a9ceb64a9f9f2b90fdf621ca325a9e81736cfaf2')
CONSENT = 'e4f3558ed96f5d7de595d5d4bafb975d9de64863e761d169a06374df743e11c1'
CHANGES = {MANAGER, '/application/av/gddmedia.exe', '/application/av/libsystem.dll',
           '/application/av/libvideo.dll', '/application/navi/gddnavi.exe',
           '/application/navi/lccode_korean_lit.lcs','/application/navi/nfdnavigui_lit.gcf',
           '/application/navi/resource.rsc'}
DEST = HOME/'A010-base-delta89-PC-HOLD'


def identify(pair):
    return tuple(sha256(i).hexdigest() for i in pair)


def subset(pair, manager):
    if identify(pair)!=BASE89 or sha256(manager).hexdigest()!=CONSENT:
        raise ValueError('unverified base or manager')
    return _select(pair,CHANGES|OWNED,{MANAGER:manager})


def _select(pair,keep,patches):
    if not __debug__ or not patches.keys()<=keep or not keep<=CHANGES|OWNED:
        raise ValueError('invalid private member selection')
    return _stream_table(pair,keep,patches)


def _stream_table(pair,keep,patches,*,compact=False):
    from extract_spd import MAX_MEMBER
    if not __debug__ or not keep or not patches.keys()<=keep:
        raise ValueError("require an audited non-empty selection")
    if compact:
        from oasis89_hot import REORDERED89
        if (set(patches)!={TARGET} or len(patches[TARGET])!=9473084 or
                sha256(patches[TARGET]).hexdigest()!=COMPACT):
            raise ValueError("require the verified PC-only AV resource")
    header,payload=pair
    head=bytearray(header[:0x120])
    streams=bytearray()
    items=iter(zip(app_files(*pair),read_members(*pair),strict=True))
    pos=0x120
    total=0
    saved={}
    # Retain the original directory table, including valid empty directories.
    for _ in range(unpack_from('<I',head,0x100)[0]):
        size,data_size,count=unpack_from('<3I',header,pos)
        offset=pos+size-data_size
        assert offset==pos+16+2*header[pos+15] and offset<=pos+size
        folder=bytearray(header[pos:offset])
        start=len(folder)
        kept=0
        for __ in range(count):
            (path,original),(_,_,raw,info,records)=next(items)
            key=path.casefold()
            end=int(records[-1]['header_md5_offset'],16)+32
            assert int(info['name_offset'],16)==offset+8 and original==raw and offset<end<=pos+size
            if key in keep:
                content=patches.get(key,original)
                assert key not in saved
                if key==MANAGER:assert len(records)==1 and len(content)==len(original)
                entry=bytearray(header[offset:end])
                if compact and key==TARGET:
                    if (sha256(original).hexdigest()!=REORDERED89 or
                            [c['bytes'] for c in records]!=[33554432,33554432,11107585] or
                            entry[4]!=3 or end-offset!=len(entry)):
                        raise ValueError('unknown AV split')
                    # Keep the first descriptor and the complete original name.
                    # The single stream is below the first 32 MiB boundary.
                    entry[4]=1
                    del entry[-64:]
                    records=records[:1]
                    assert int(records[0]['header_md5_offset'],16)+32==offset+len(entry)
                pack_into('<I',entry,0,len(content))
                begin=0
                for k,rec in enumerate(records):
                    i=int(rec['header_md5_offset'],16)-offset
                    if key in patches:
                        stop=len(content) if k+1==len(records) else begin+rec['bytes']
                        piece=content[begin:stop]
                        assert 0<len(piece)<=MAX_MEMBER
                        block=zlib.compress(piece,9)
                        entry[i:i+32]=descriptor(piece,len(streams),len(block))
                        begin=stop
                    else:
                        j=int(rec['offset'],16)
                        block=payload[j:j+rec['packed_bytes']]
                        pack_into('<I',entry,i+20,len(streams))
                    streams.extend(block)
                folder.extend(entry)
                total+=len(content)
                kept+=1
                saved[key]=sha256(content).hexdigest()
            offset=end
        assert offset==pos+size
        pack_into('<3I',folder,0,len(folder),len(folder)-start,kept)
        head.extend(folder)
        pos+=size
    assert pos==len(header) and next(items,None) is None and set(saved)==keep
    for k,n in ((0x24,len(head)),(0x104,len(saved)),(0x110,total),(0x118,len(streams))):
        pack_into('<I',head,k,n)
    head[0x28:0x38]=md5(head[0x38:]).digest()
    short=bytes(head),bytes(streams)
    assert hashes(short)==saved
    return short


def verify(actual,expected,stock,full):
    if (len(stock)!=119 or len(full)!=125 or set(full)-set(stock)!=OWNED
            or set(actual)!=CHANGES|OWNED or len(expected)!=125
            or expected!=stock|actual or expected!=full|{MANAGER:CONSENT,BACKGROUND:stock[BACKGROUND]}
            or {p for p in stock if stock[p]!=expected[p]}!=CHANGES
            or TARGET in actual or BACKGROUND in actual):
        raise ValueError('unexplained retained or changed member')


def prepare():
    parent=directory('base')
    if (not __debug__ or DEST.resolve()!=DEST or DEST.exists() or disk_usage(HOME).free<=16<<30):
        raise ValueError('require fresh monitored PC workspace')
    assert (digest(parent/'manifest.json'),digest(parent/'installed.json'))==PINS['base']
    stock=read(OEM/'GD13MY',OFFICIAL)
    pair=read(parent/'USB/GD13MY',BASE89)
    def manager(archive):
        value,=[b for n,b in app_files(*archive) if n.casefold()==MANAGER]
        return value
    short=subset(pair,stock_consent(manager(stock),manager(pair)))
    complete=json.loads((parent/'installed.json').read_bytes())
    clean=hashes(stock)
    expected=clean|hashes(short)
    verify(hashes(short),expected,clean,complete)
    DEST.mkdir()
    archive=DEST/'archive'
    archive.mkdir()
    for n,data in zip(ARCHIVE_NAMES,short,strict=True):
        (archive/n).write_bytes(data)
    for n,data in derive(OEM,archive).items():
        (archive/n).write_bytes(data)
    check_ini(archive/'install.ini',False)
    usb=DEST/'USB'
    usb.mkdir()
    refs=directory('full119')/'USB/COMMON'
    info=stage_install(usb,OEM,inventory(OEM),archive,DEST,pc_maps88=refs)
    assert len(info)==verify_copy(usb,info)==44
    assert identify(load(usb/'GD13MY'))==identify(short)
    for name,obj in [('installed',expected),('manifest',{'files':info})]:
        (DEST/(name+'.json')).write_bytes(json.dumps(obj,sort_keys=True,indent=2).encode())
    print('APP bytes',list(map(len,pair)),list(map(len,short)),identify(short))
    print('pair',tuple(digest(DEST/(n+'.json')) for n in ('manifest','installed')))


if __name__=='__main__':
    prepare()
