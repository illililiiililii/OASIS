"""Load the exact optional Win64 integer converter, using host buffers only."""
from ctypes import CDLL, c_void_p, c_uint32, c_int, create_string_buffer, sizeof
from hashlib import sha256
from pathlib import Path
from threading import get_ident

PIN = '97e1168fe2e02aaf0b3094ef1c22e07d19fbf4998d696484a08c3a5e6e245555'
HOME = Path(__file__).resolve().parents[2]/'Workspace/astra92'


def native():
    binary=HOME/f'color-{PIN}.dll'
    if (not __debug__ or sizeof(c_void_p)!=8 or binary.resolve(strict=True)!=binary
            or sha256(binary.read_bytes()).hexdigest()!=PIN):
        raise ValueError('pinned x64 color helper required')
    function=CDLL(str(binary)).oasis_color92
    function.argtypes=[c_void_p,c_uint32,c_void_p,c_uint32]
    function.restype=c_int
    owner=get_ident()
    out=create_string_buffer(1536000)

    def convert(raw):
        if type(raw) is not bytes or len(raw)!=576000 or get_ident()!=owner:
            raise ValueError('full host I420 image on owning thread required')
        if function(raw,len(raw),out,sizeof(out))!=1:
            raise RuntimeError('no converted frame')
        return out.raw
    return convert
