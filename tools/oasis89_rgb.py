"""Opt-in native scanout for detached PC snapshots. Never load code from guest media."""
from ctypes import CDLL,c_uint,c_int,c_void_p,c_char_p,c_ubyte,cast,addressof,c_size_t
from hashlib import sha256
from pathlib import Path

LIB=Path(__file__).resolve().parents[2]/'Workspace/astra89/rgb2/rgb89.dll'
PIN='176d61e9153faa9506fd7b4d8f4967a4dd0bf461ab93416c315694a4bcf65580'


def ptr(value):
    if isinstance(value,bytes):
        return cast(c_char_p(value),c_void_p)
    if isinstance(value,bytearray):
        return (c_ubyte*len(value)).from_buffer(value)
    return cast(c_char_p(bytes(value)),c_void_p)


class Native89:
    def __init__(self, *, compact90=False):
        self.same90 = None
        if compact90:
            compare = CDLL('msvcrt').memcmp
            compare.argtypes = (c_void_p, c_void_p, c_size_t)
            compare.restype = c_int
            self.same90 = compare
        if LIB.resolve()!=LIB or sha256(LIB.read_bytes()).hexdigest()!=PIN:
            raise ValueError('local PC scanout build mismatch')
        self.dll=CDLL(str(LIB))
        p=c_void_p
        u=c_uint
        self.primary=self.dll.primary89
        self.primary.argtypes=[p,u,u,u,p,u,u,p,u,u,c_int]
        self.layer=self.dll.layer89
        self.layer.argtypes=[p,u,u,u,p,u,u,p,u,u,u,u,u,c_int,c_int,c_int]
        self.primary.restype=self.layer.restype=c_int

    def __call__(self,display,scanout):
        (base,w,h,pitch,_),src,video,back,key,planes=scanout
        if not (1<=w<=2048 and 1<=h<=2048 and 2*w<=pitch<=20480):
            raise ValueError('invalid LCD dimensions')
        hdr=f'P6\n{w} {h}\n255\n'.encode('ascii')
        if self.same90 is None:
            b=bytearray(hdr)+bytearray(3*w*h)
        else:
            b=bytearray(len(hdr)+3*w*h)
            b[:len(hdr)]=hdr
        buf=(c_ubyte*(3*w*h)).from_buffer(b,len(hdr))
        key=-1 if key is None else key
        args=(buf,len(buf),w,h,ptr(src),len(src),pitch)
        if self.primary(*args,None if back is None else ptr(back),
                        0 if back is None else len(back),0 if back is None else video[3],key):
            raise ValueError('short or invalid primary plane')
        alpha=display.global_alpha
        for layer,(_,x,y,cols,rows,sw,sh,stride,span),raw in planes:
            gfx,opacity=(-1,255) if alpha is None else alpha
            if not layer:
                opacity=255
            mask=key if gfx else -1
            if len(raw)!=span:
                raise ValueError('short UYVY snapshot')
            if not opacity or (gfx==255 and mask<0):
                continue
            rgb=display.convert_uyvy(raw,sw,sh,stride,(cols,rows))
            if self.layer(*args,ptr(rgb),len(rgb),x,y,cols,rows,mask,gfx,opacity):
                raise ValueError('invalid UYVY composition')
        if self.same90 is None:
            uniform=b.startswith(b[len(hdr):len(hdr)+3]*(w*h),len(hdr))
        else:
            # All adjacent RGB triples must agree. Both spans are read-only
            # views of this private, pinned output, excluding the PPM header.
            start=addressof(buf)
            uniform=len(buf)==3 or self.same90(start,start+3,len(buf)-3)==0
        report=dict(status='captured',base=hex(base),width=w,height=h,stride=pitch,uniform=uniform)
        if planes:
            report['uyvy_planes']=len(planes)
        return report,bytes(b)
