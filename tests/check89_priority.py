"""Only switch two existing .061 APP members in RAM. No installation target arguments."""
from struct import unpack_from,pack_into
from hashlib import md5
import json
from check89_candidate import (HOME,ARCHIVES,FOLDERS,PINS,load,hashes,identify,digest,app_files)
from oasis89_delta import BACKGROUND,MANAGER
from av10_keep import read_members

WORK=HOME/'enhanced89firstW'
UP=HOME/'A010-first18pc-PC-HOLD'
WITNESS=('6fc067b15411e7c357ea2faf075f7ab69e62cfcf496289ae89b279eca5e08dbc',PINS[0][1])


def ahead(pair):
    if not __debug__ or identify(pair) not in ARCHIVES:
        raise ValueError('only the two reviewed PC-only selective archives')
    header,stream=pair
    assert unpack_from('<III',header,0x140)==(192,136,2)
    assert header[0x150:0x178].decode('utf-16le')=='/DiskA/Application\0\0'
    files=list(app_files(*pair))
    assert [name.casefold() for name,raw in files[:2]]==[BACKGROUND,MANAGER]
    a,b=list(read_members(*pair))[:2]
    ra,=a[-1]
    rb,=b[-1]
    assert [int(k['header_md5_offset'],16) for k in (ra,rb)]==[0x198,0x1e0]
    first,second=ra['packed_bytes'],rb['packed_bytes']
    assert int(ra['offset'],16)==0 and int(rb['offset'],16)==first
    # Both have exactly one descriptor in the same folder. Keep the .061
    # directory order and all other member offsets, contents and metadata.
    h=bytearray(header)
    bmp,exe=header[0x178:0x1b8],header[0x1b8:0x200]
    # The descriptors follow variable-length UTF-16 names. Relocate the
    # existing descriptor offsets along with each entire directory entry.
    h[0x178:0x200]=exe+bmp
    pack_into('<I',h,int(rb['header_md5_offset'],16)-len(bmp)+20,0)
    pack_into('<I',h,int(ra['header_md5_offset'],16)+len(exe)+20,second)
    h[0x28:0x38]=md5(h[0x38:]).digest()
    end=first+second
    result=(bytes(h),stream[first:end]+stream[:first]+stream[end:])
    assert list(app_files(*result))==[files[1],files[0],*files[2:]]
    assert hashes(pair)==hashes(result) and list(map(len,pair))==list(map(len,result))
    return result


PIN=('03ea1f7191076b320f34413da4ec2c6c69b3e262611811851675f20bdc7793c4',
     '652b6153f7c3b0534e6c067ef2fd8067a8b1e7aa19c3548884bfccf7e96dfd02')
RETURN=('9494ca953679961ca451407453be4b1ca679765ffb829d795f79e8b3fe69f8db',
        '19a9b8113dede95a9de5c4d2bb619f4e4fd12720d28553f82011f393a2e5aa27')


def only_install():
    result=checked(0)
    assert identify(result)==PIN
    return [(result,json.loads((FOLDERS[0]/'installed.json').read_bytes()))]


def checked(i):
    folder=FOLDERS[i]
    assert folder.resolve()==folder
    assert tuple(digest(folder/(f+'.json')) for f in ('manifest','installed'))==PINS[i]
    base=load(folder/'USB/GD13MY')
    assert identify(base)==ARCHIVES[i]
    new=ahead(base)
    if identify(new)!=(PIN,RETURN)[i]:raise ValueError('unexpected member order')
    return new


if __name__=='__main__':
    import sys
    if sys.argv[1:]:raise ValueError('no external paths')
    for i in (0,1):
        proof=checked(i)
        print(i,identify(proof),list(map(len,proof)),flush=True)
