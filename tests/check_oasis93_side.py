"""A011-R15 isolated .061 experiment. Preserve the original RBMedia chain on both paths."""
from hashlib import sha256, md5
from struct import unpack_from, pack_into
import zlib

from av10_keep import read_members
from build_gd13my_app_archive import descriptor
from check_a011_r14_keep_rb import (TARGET, RADIO, R14, OWNED, selection, record, folder,
                                   app_files, read, sizes, hashes, budget, OEM, OFFICIAL)
from check_a011_r14_warning import DISPATCH_PIN
from oasis89_atlas import PROTECTED
from oasis89_native_gcf import index_layout, LIMIT, unpack
from oasis89_delta import identify, _stream_table
from oasis91_rear import PRIORITY

VERSION = 'A011-R15'
ATLAS = '/application/navi/nfdnavigui_lit.gcf'
SIDE = '/application/navi/oasisav.gcf'
OWN = OWNED | {SIDE}
MEDIA = '8d91bfeea3ca4787756926b348cfcfe7528efbb194b483b3740873a067a2bf6c'
RADIO_PIN = 'b4cc1a8fc9c591b01e991be7e1a46009061ab08d2da90e8ef36f597cffcc647e'
PREVIOUS = '/DiskA/Application/AV/RBMedia_lit.gcf'
CURRENT = '/DiskA/Application/NAVI/oasisav.gcf'


def pack_images(data, av):
    ix, n, head, shots = index_layout(data)
    assert n == (675 if av else 2222)

    def image(buf, index):
        start = head + unpack_from('<I', buf, ix+20*index+16)[0]
        end = start + 7 + unpack_from('<I', buf, start+3)[0]
        assert head <= start < end <= len(buf)
        return start, buf[start:end]

    refs = [image(data, i)[0] for i in range(n)]
    order = sorted(set(refs))
    assert len(order) == (675 if av else 2189) and order[0] == head
    preserve = {refs[i] for i in PROTECTED.union(PRIORITY)} if av else set()
    if av:
        assert [refs[i] for i in PRIORITY] == order[:len(PRIORITY)]
    packed = {}
    for a, b in zip(order, order[1:]+[len(data)]):
        assert a+7+unpack_from('<I',data,a+3)[0] == b
        assert data[a:a+3] == b'RC\x01' and data[a+11:a+13] == b'BM'
        if a in preserve or b-a > LIMIT+11 or (not av and b-a <= 50000):
            continue
        payload = zlib.compress(data[a+11:b], 6)
        if len(payload)+11 < b-a:
            packed[a] = (b-a-11-len(payload),
                         b'RC\x08'+(len(payload)+4).to_bytes(4,'little')+data[a+7:a+11]+payload)
    if not av:
        chosen = sorted(packed, key=lambda a:(-packed[a][0], -a))[:100]
        packed = {a:packed[a] for a in chosen}
    out = bytearray(data[:head])
    loc = {}
    for a, b in zip(order, order[1:]+[len(data)]):
        loc[a] = len(out)
        out.extend(packed[a][1] if a in packed else data[a:b])
    for i,a in enumerate(refs):
        pack_into('<I',out,ix+20*i+16,loc[a]-head)
    assert index_layout(out) == (ix,n,head,shots)
    assert len(set(loc.values())) == len(order)
    for i,a in enumerate(refs):
        b,item = image(out,i)
        assert b == loc[a] and (unpack(item) if a in packed else item) == image(data,i)[1]
        if av and i in PRIORITY:
            assert a == b and a not in packed
    assert len(packed) == (585 if av else 100)
    assert len(out) == (17150657 if av else 28139349)
    if av:
        assert sha256(out).hexdigest() == MEDIA
    return bytes(out)


def media_path(blob):
    assert sha256(blob).hexdigest() == DISPATCH_PIN
    old = PREVIOUS.encode('utf-16le')+bytes(2)
    new = CURRENT.encode('utf-16le')+bytes(2)
    assert len(new) <= len(old) and blob.count(old) == 1 and new not in blob
    result = blob.replace(old,new.ljust(len(old),b'\0'))
    assert len(result) == len(blob) and result.count(new) == 1 and sha256(result).hexdigest() == RADIO_PIN
    return result


def encode(up, changes):
    # Only the two GCF members change their descriptor count. The new filename
    # occupies the same 12 UTF-16 slots as the last NAVI library name.
    assert set(changes) == {ATLAS, RADIO, SIDE}
    header, payload = up
    items = iter(zip(app_files(*up), read_members(*up), strict=True))
    head = bytearray(header[:0x120])
    streams = bytearray()
    pos = 0x120
    expected = {}
    total = 0
    for _ in range(unpack_from('<I',head,0x100)[0]):
        size,data_size,count = unpack_from('<3I',header,pos)
        offset = pos+size-data_size
        assert offset == pos+16+2*header[pos+15]
        group = bytearray(header[pos:offset])
        start = len(group)
        kept = 0
        for j in range(count):
            (path,original),(_,_,raw,info,records) = next(items)
            name = path.casefold()
            end = int(records[-1]['header_md5_offset'],16)+32
            assert int(info['name_offset'],16) == offset+8 and original == raw and end <= pos+size
            prefix = header[offset:int(records[0]['header_md5_offset'],16)]
            offset = end
            if name == TARGET:
                continue
            names = [name]
            if name == '/application/navi/i30lc50.dll':
                assert j == count-1 and prefix[7] == 12
                names.append(SIDE)
            for key in names:
                value = changes.get(key, original)
                assert key not in expected
                entry = bytearray(prefix)
                if key == SIDE:
                    entry[8:] = (SIDE.split('/')[-1]+'\0').encode('utf-16le')
                    assert len(entry) == len(prefix)
                if key in changes:
                    assert 0 < len(value) <= 32*1024**2
                    entry[4] = 1
                    pack_into('<I',entry,0,len(value))
                    compressed = zlib.compress(value,9)
                    entry.extend(descriptor(value,len(streams),len(compressed)))
                    streams.extend(compressed)
                else:
                    for rec in records:
                        k = int(rec['header_md5_offset'],16)
                        desc = bytearray(header[k:k+32])
                        pack_into('<I',desc,20,len(streams))
                        entry.extend(desc)
                        at = int(rec['offset'],16)
                        streams.extend(payload[at:at+rec['packed_bytes']])
                group.extend(entry)
                expected[key] = sha256(value).hexdigest()
                total += len(value)
                kept += 1
        assert offset == pos+size
        pack_into('<3I',group,0,len(group),len(group)-start,kept)
        head.extend(group)
        pos += size
    assert pos == len(header) and next(items,None) is None and len(expected) == 18
    for k,v in ((0x24,len(head)),(0x104,len(expected)),(0x110,total),(0x118,len(streams))):
        pack_into('<I',head,k,v)
    head[0x28:0x38] = md5(head[0x38:]).digest()
    result = bytes(head),bytes(streams)
    assert hashes(result) == expected
    return result


def build():
    if not __debug__:
        raise ValueError('checks required')
    base = read(OEM/'GD13MY',OFFICIAL)
    rel = record('enhanced',R14)
    up = read(folder('enhanced',R14)/'USB/GD13MY',tuple(rel['archive']))
    _,roots,_,archives,_ = selection(True)
    old = read(roots[1]/'USB/GD13MY',archives[1])
    files = {k.casefold():v for k,v in app_files(*up)}
    assert list(k.casefold() for k,v in app_files(*base)
                if 'rbmedia'.encode('utf-16le') in v.lower()) == [RADIO]
    changes = {SIDE:pack_images(files[TARGET],True), ATLAS:pack_images(files[ATLAS],False),
               RADIO:media_path(files[RADIO])}
    install = encode(up,changes)
    undo = _stream_table(old,set(hashes(old))-{TARGET},{})
    stock,delta,back = map(hashes,(base,install,undo))
    after = stock | delta
    assert TARGET not in delta and TARGET not in back and SIDE not in stock
    assert len(stock) == 119 and len(after) == 126 and len(back) == 11
    assert {k for k in stock if after[k]!=stock[k]} == set(back) == set(delta)-OWN
    assert {k:v for k,v in (after|back).items() if k not in OWN} == stock
    assert {k for k,v in hashes(up).items() if v!=after[k]} == {RADIO,ATLAS,TARGET}
    before,write,restore = map(sizes,(base,install,undo))
    active = before|write
    ready = {k:v for k,v in active.items() if k not in OWN}
    stages = dict(install=budget(before,write),restore=budget(ready,restore),
                  without_seventh=budget(ready|{SIDE:write[SIDE]},restore))
    assert stages['install']['margin'] >= 4250 and stages['restore']['margin'] >= 4275
    meta = dict(version=VERSION,physical=False,release=False,archive=identify(install),
                rollback_archive=identify(undo),stages=stages,owned_clusters=sum(write[k] for k in OWN),
                changed={k:after[k] for k in changes},preserved={TARGET:stock[TARGET]})
    return install,undo,stock,after,meta


if __name__ == '__main__':
    import json
    print(json.dumps(build()[-1],indent=2))
