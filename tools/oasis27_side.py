"""OASIS PC only: keep stock NAVI GUI in place across install and return."""
import json
import struct
import zlib
from hashlib import sha256, md5
from shutil import disk_usage
from av10_keep import OEM, OFFICIAL, hashes, load, app_files, read_members, ARCHIVE_NAMES
from build_gd13my_app_archive import descriptor
from oasis26_oem import ROOT, BACK, WORK, file_hash

OUT=WORK/'oasis27c'
NAME='nfdNaviGui_lit.gcf'
ALT='oasNaviGui_lit.gcf'
DIR='/Application/NAVI/'
OLD=(DIR+NAME).lower()
NEW=(DIR+ALT).lower()
EXE=(DIR+'GDdNavi.exe').lower()
NAV=0x1bd0


def build(back):
    header,payload=load((BACK if back else ROOT)/'archive')
    pins=(('7aca5ad4f158c1586fe0a175d312eb6c27a0620c2f3b6bd3d0e754a807fad556',
           '5bd91cc75275281f541e811fcfadc1ebd0cdbe7834d14a4cb6f8ad2441673404') if back else
          ('55af8655ee58060b3a3607353f09975421bef0dadd6464839e343f5a4a132f07',
           'a33ae79f6fca9b976071b0c80a2cbd94c10ea94eab677394caa5cf802a4b94d9'))
    assert tuple(sha256(x).hexdigest() for x in (header,payload))==pins
    h=bytearray(header)
    out=bytearray()
    original=NAME.encode('utf-16le')
    replacement=ALT.encode('utf-16le')
    assert len(original)==len(replacement) and header.count(original)==1
    expected={}
    spans=[]
    for (path,raw),(_,_,_,entry,rows) in zip(app_files(header,payload),read_members(header,payload),strict=True):
        path=path.lower()
        offset=int(entry['name_offset'],16)
        if path==OLD:
            assert offset==0x2070 and len(rows)==2
            if back:
                cut=(offset-8,int(rows[-1]['header_md5_offset'],16)+32,len(raw))
                continue
            h[offset:offset+len(original)]=replacement
            path=NEW
        if path==EXE and not back:
            assert len(rows)==1 and raw.count(original)==1 and raw.find(original)==0x2ecbd8
            assert replacement not in raw
            raw=raw.replace(original,replacement)
        assert path not in expected
        expected[path]=sha256(raw).hexdigest()
        begin=len(out)
        for row in rows:
            pos=int(row['offset'],16)
            index=int(row['header_md5_offset'],16)
            packed=payload[pos:pos+row['packed_bytes']]
            if path==EXE and not back:
                packed=zlib.compress(raw,9)
                h[index:index+32]=descriptor(raw,len(out),len(packed))
            struct.pack_into('<I',h,index+20,len(out))
            out.extend(packed)
        if path in (EXE,NEW):
            spans.append((path,offset-8,index+32,begin,len(out)))
    if back:
        a,b,length=cut
        assert (a,b,length)==(0x2068,0x20d8,48440320)
        assert struct.unpack_from('<III',h,NAV)==(1632,1568,22)
        del h[a:b]
        struct.pack_into('<III',h,NAV,1632-(b-a),1568-(b-a),21)
        struct.pack_into('<I',h,0x104,len(expected))
        struct.pack_into('<I',h,0x110,struct.unpack_from('<I',h,0x110)[0]-length)
    else:
        # Publish side resource before the executable referencing it.
        assert [x[0] for x in spans]==[EXE,NEW]
        (_,a,b,_,_),(_,c,d,_,_)=spans
        h[a:d]=h[c:d]+h[b:c]+h[a:b]
        h[40:56]=md5(h[56:]).digest()
        ordered=bytearray()
        for *_,records in sorted(read_members(bytes(h),bytes(out)),key=lambda row:int(row[-2]['name_offset'],16)):
            for row in records:
                src=int(row['offset'],16)
                struct.pack_into('<I',h,int(row['header_md5_offset'],16)+20,len(ordered))
                ordered.extend(out[src:src+row['packed_bytes']])
        assert len(ordered)==len(out)
        out=ordered
    struct.pack_into('<I',h,0x24,len(h))
    struct.pack_into('<I',h,0x118,len(out))
    h[40:56]=md5(h[56:]).digest()
    pair=(bytes(h),bytes(out))
    assert hashes(pair)==expected
    return pair,expected


def main():
    if not __debug__ or OUT.exists() or disk_usage(WORK).free<16*1024**3:
        raise ValueError('Fresh isolated trial required')
    stock=load(OEM/'GD13MY')
    assert tuple(sha256(x).hexdigest() for x in stock)==OFFICIAL
    official=hashes(stock)
    del stock
    for back in (False,True):
        root=OUT/('return' if back else 'install')
        pair,changes=build(back)
        final=official|changes
        assert final[OLD]==official[OLD] and OLD not in changes
        if back:
            assert final==official and len(changes)==117
        else:
            assert len(changes)==122 and len(final)==124
            before=json.loads((ROOT/'installed.json').read_bytes())
            assert {p for p in final if final[p]!=before.get(p)}=={OLD,NEW,EXE}
            assert final[NEW]==before[OLD]
        archive=root/'archive'
        archive.mkdir(parents=True)
        for name,b in zip(ARCHIVE_NAMES,pair,strict=True):
            (archive/name).write_bytes(b)
        (root/'installed.json').write_text(json.dumps(final,sort_keys=True,indent=2))
        print(root.name,[file_hash(archive/k) for k in ARCHIVE_NAMES],file_hash(root/'installed.json'))


if __name__=='__main__':
    main()
