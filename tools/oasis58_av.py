"""Read-only sources. Apply reviewed in-place pixel ranges to a PC COW volume only."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from retheme_gd13my_gcf import (ARCHIVE_NAMES, AV, AV_CAMERA_RESOURCES, AV_PROTECTED_SHOTS,
                                app_files, bitmap_layout, index_layout)

STOCK = '4db258c8210b30def00df799cb722d57e0116ae21a4ebb0674507faf5dee5496'
ART = 'ea686d824fccd93c84f78bf5278ccffad94886a78813feedef55ba39bb99c2fd'


def art():
    base = Path(__file__).resolve().parents[1]/'build/native-capsules-release/app/GD13MY'
    pair = tuple((base/name).read_bytes() for name in ARCHIVE_NAMES)
    assert [sha256(b).hexdigest() for b in pair] == [
        '3a6f38159590ebba263d00af50feb2f36d2c72bfe676b03674082ec9ad20c347',
        'b507890f67089fbbbded079b5c6d268d44a29d151eef6599f91a0aaccde3b9b0']
    data = next(b for n,b in app_files(*pair) if n==AV)
    assert sha256(data).hexdigest()==ART
    return data


def ranges(before, after):
    if not __debug__ or sha256(before).hexdigest()!=STOCK or sha256(after).hexdigest()!=ART:
        raise ValueError('require .061 and reviewed capsule artwork')
    index,count,base,shots=index_layout(before)
    assert len(before)==len(after) and before[:base]==after[:base]
    cursor=base
    for n in range(count):
        pos=index+20*n
        guid=before[pos:pos+16]
        offset=base+unpack_from('<I',before,pos+16)[0]
        start,end,*_=bitmap_layout(before,offset)
        assert cursor<=start<end<=len(before) and before[cursor:start]==after[cursor:start]
        if before[start:end]!=after[start:end]:
            if n in AV_CAMERA_RESOURCES or any(guid in shots[i] for i in AV_PROTECTED_SHOTS):
                raise ValueError(f'protected bitmap {n}')
            yield n,start,end
        cursor=end
    assert before[cursor:]==after[cursor:]


def layout(fs):
    return tuple(fs.fs.get_cluster_chain(fs._get_dir_entry(AV).get_cluster()))


def overlay(fs, volume):
    """No FAT resize, directory writes or sector writes to a base file."""
    from oasis32_view import Partition
    if not isinstance(volume, Partition) or not volume.allow or not __debug__:
        raise ValueError('PC COW partition required')
    before, after = fs.readbytes(AV), art()
    spans = list(ranges(before, after))
    chain = layout(fs)
    size = fs.fs.bytes_per_cluster
    assert size % 512 == 0 and (len(before)+size-1)//size == len(set(chain)) == len(chain)
    changed = 0
    for i,cluster in enumerate(chain):
        address = fs.fs.get_data_cluster_address(cluster)
        for offset in range(0, size, 512):
            start = i*size+offset
            data = after[start:start+512]
            if data == before[start:start+512]:
                continue
            volume.seek(address+offset)
            assert volume.read(len(data)) == before[start:start+512]
            volume.seek(address+offset)
            assert volume.write(data) == len(data)
            changed += 1
    print('AV58',len(spans),'bitmaps',changed,'sectors',flush=True)
    return chain


def verify(fs, chain):
    if layout(fs)!=chain or sha256(fs.readbytes(AV)).hexdigest()!=ART:
        raise ValueError('AV placement or readback changed')
