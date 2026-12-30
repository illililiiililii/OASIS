"""Optional, synchronous Win64 packing of complete immutable I420 host pictures."""
from ctypes import CDLL,c_void_p,c_uint32,c_int,create_string_buffer,sizeof
from hashlib import sha256
from pathlib import Path
from threading import get_ident

PIN='1eb55bdf5cb93224c7f32fc762249a6553dfa11e5e349b773a1154773b8f1c03'
BINARY=Path(__file__).resolve().parents[2]/'Workspace/astra92/pack96-1/pack96.dll'


def load():
    if (not __debug__ or sizeof(c_void_p)!=8 or BINARY.resolve(strict=True)!=BINARY
            or sha256(BINARY.read_bytes()).hexdigest()!=PIN):
        raise ValueError('reviewed x64 packing helper required')
    fn=CDLL(str(BINARY),winmode=0x800).oasis_pack96
    fn.argtypes=[c_void_p,c_uint32,c_void_p,c_uint32]
    fn.restype=c_int
    return fn


def packer():
    fn=load()
    thread=get_ident()
    stage=create_string_buffer(768000)
    def convert(image):
        if type(image)is not bytes or len(image)!=576000 or get_ident()!=thread:
            raise ValueError('complete picture required on owning thread')
        if fn(image,len(image),stage,sizeof(stage))!=1:
            raise RuntimeError('color transfer failed')
        return stage.raw
    return convert
