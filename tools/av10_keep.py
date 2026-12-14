"""One controlled omission on an isolated RC5 bench. Never flash this fixture."""
from hashlib import md5, sha256
from pathlib import Path
from struct import pack_into, unpack_from
from shutil import disk_usage
import json
import argparse

from build_gd13my_app_archive import ARCHIVE_NAMES, app_files, read_members
from build_gd13my_bench_metadata import derive
from stage_gd13my_media import stage_install, inventory, verify_copy

WORK = Path('D:/GD13MY-Dev-Interim/Workspace')
LAB = WORK/'accel10'
REF = WORK/'rc5/archive'
OEM = Path('D:/i30_2013')
TARGET = '/application/av/rbmedia_lit.gcf'
PINS = ('7f9681aecd844fcb4114362612751a08ad7cb1158018c2efe5c3ac1511e0f64d',
        '35588359ccf5c0d5ab1ef4851d845d6a15158d6d9364414ea148d4111e462075')


def load(root):
    return tuple((root/n).read_bytes() for n in ARCHIVE_NAMES)


def hashes(pair):
    return {p.casefold():sha256(b).hexdigest() for p,b in app_files(*pair)}


OFFICIAL = ('1aaac7c063ce65b480bb67a05e49838aefd0af2026609216efc1b8aa86438bf7',
            '491ddb63c33d7c83a954a3d3e4096053837f9c85415ed440187bb81578938d61')


def omit(pair, *, rollback=False):
    if tuple(sha256(b).hexdigest() for b in pair)!=(OFFICIAL if rollback else PINS):
        raise ValueError('Wrong source pair')
    original=hashes(pair)
    if rollback:
        if len(original)!=119 or original[TARGET]!='4db258c8210b30def00df799cb722d57e0116ae21a4ebb0674507faf5dee5496':
            raise ValueError('Unexpected original')
        return _without_rb(pair, original)
    from retheme_gd13my_gcf import index_layout
    stock,theme=[next(blob for path,blob in app_files(*p) if path.casefold()==TARGET)
                 for p in (load(OEM/'GD13MY'),pair)]
    if len(original)!=123 or sha256(stock).hexdigest()!='4db258c8210b30def00df799cb722d57e0116ae21a4ebb0674507faf5dee5496' or original[TARGET]!='c8ff58bc0114f0352a0e84741ff4b5a76f7ebf7ddb19d893efb6542752a721f1':
        raise ValueError('Unexpected resource')
    if len(stock)!=len(theme) or index_layout(stock)!=index_layout(theme) or stock[:index_layout(stock)[2]]!=theme[:index_layout(theme)[2]]:
        raise ValueError('Changed resource table')
    return _without_rb(pair, original)


def _without_rb(pair, original):
    header,payload=pair
    if unpack_from('<I',header,0x104)[0]!=len(original):
        raise ValueError('Unexpected member count')
    h=bytearray(header)
    out=bytearray()
    cut=None
    for (name,_),(_,_,data,e,records) in zip(app_files(*pair),read_members(*pair),strict=True):
        if name.casefold()==TARGET:
            cut=(int(e['name_offset'],16)-8,int(records[-1]['header_md5_offset'],16)+32,len(data))
            continue
        for row in records:
            addr=int(row['header_md5_offset'],16)
            pack_into('<I',h,addr+20,len(out))
            offset=int(row['offset'],16)
            out.extend(payload[offset:offset+row['packed_bytes']])
    if cut!=(0x1990,0x1a18,78216449) or unpack_from('<3I',h,0x1488)!=(0x590,0x550,19):
        raise ValueError('Unexpected AV directory structure')
    start,end,length=cut
    del h[start:end]
    pack_into('<3I',h,0x1488,0x590-(end-start),0x550-(end-start),18)
    for addr,val in [(0x24,len(h)),(0x104,len(original)-1),(0x110,unpack_from('<I',header,0x110)[0]-length),(0x118,len(out))]:
        pack_into('<I',h,addr,val)
    h[0x28:0x38]=md5(h[0x38:]).digest()
    result=bytes(h),bytes(out)
    del original[TARGET]
    if hashes(result)!=original:
        raise ValueError('Unexpected member change')
    return result


if __name__=='__main__':
    if not __debug__ or LAB.resolve()!=LAB or disk_usage(LAB).free<16*1024**3:
        raise ValueError('Bench location, assertions or space')
    parser=argparse.ArgumentParser()
    parser.add_argument('--rollback-experiment', action='store_true',
                        help='Lab-only 118 files. Requires intact original RB. Never emergency recovery.')
    parser.add_argument('--return-four', action='store_true',
                        help='Pinned PC rollback including four exact AA deletions')
    args=parser.parse_args()
    rollback=args.rollback_experiment or args.return_four
    pair=omit(load(OEM/'GD13MY' if rollback else REF),rollback=rollback)
    root=LAB/('ROLLBACK-EXPERIMENT-NOT-FOR-USB' if rollback else 'KEEP-EXPERIMENT-NOT-FOR-USB')
    if args.return_four:
        root=LAB/'RETURN-FOUR-NOT-FOR-USB'
    root.mkdir()
    archive=root/'archive'
    archive.mkdir()
    for name,blob in zip(ARCHIVE_NAMES,pair):
        (archive/name).write_bytes(blob)
    for name,blob in derive(OEM,archive,retained_return=args.return_four).items():
        (archive/name).write_bytes(blob)
    usb=root/'USB'
    usb.mkdir()
    expected=stage_install(usb,OEM,inventory(OEM),archive,root,retained_return=args.return_four)
    print(verify_copy(usb,expected))
    (root/'manifest.json').write_text(json.dumps({'files':expected},indent=2))
