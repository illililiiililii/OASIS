"""Only in-memory, pinned .061 AV components."""
from hashlib import sha256
from check89_artsize import pair
from oasis89_native_gcf import native
from oasis53_arm import stock
from oasis27_delta import ZLIB

GFILE='f038dcbefa1b2a0cbbd844a214f834b0b0bf6159eac914d9c433f1a3ac43909b'
HMI='afa2f31dff68652030e3bddc8d7e446623fdfbb925578371a3a91bcb42d6c9f4'


def build():
    assert __debug__
    a,b=pair()
    data,changes=native(a,b)
    print(len(data),sha256(data).hexdigest(),len(changes),min(changes.values(),key=lambda v:v[1]),
          max(changes.values(),key=lambda v:v[1]),flush=True)
    files=stock()
    for k,pin in [('HMI.dll',HMI),('gFile.dll',GFILE),('zlibce600.dll',ZLIB)]:
        assert sha256(files[k]).hexdigest()==pin
    return files,b,data,changes


if __name__=='__main__':build()
