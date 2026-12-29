"""Test-only integer I420 to BGRA, matching ce_aa_bgra.h before GDI."""

WIDTH, HEIGHT = 800, 480
Y = WIDTH*HEIGHT
BGRA = 4*Y


def convert(data):
    if len(data) != Y*3//2:
        raise ValueError('expected one complete 800x480 I420 snapshot')
    import numpy as np
    src = np.frombuffer(data,dtype=np.uint8)
    # Two scan lines share chroma. Signed 32-bit intermediates are required
    # even with 8-bit inputs. Round once, before clipping each component.
    luma = src[:Y].astype(np.int32).reshape(HEIGHT//2,2,WIDTH//2,2)
    luma *= 298
    luma += 128-298*16
    u,v = (src[Y:].astype(np.int32)-128).reshape(2,HEIGHT//2,1,WIDTH//2,1)
    dest = np.empty((*luma.shape,4),dtype=np.uint8)
    work = np.empty_like(luma)
    for channel,delta in enumerate((516*u,-100*u-208*v,409*v)):
        np.add(luma,delta,out=work)
        work >>= 8
        np.clip(work,0,255,out=work)
        dest[...,channel] = work
    dest[...,3] = 255
    return dest.tobytes()

def uyvy(data):
    """Pack 4:2:0 Cb and Cr for both rows of each two-row pair."""
    if len(data)!=Y*3//2:
        raise ValueError('expected one complete 800x480 I420 snapshot')
    import numpy as np
    src=np.frombuffer(data,dtype=np.uint8)
    target=np.empty((HEIGHT//2,2,WIDTH//2,4),dtype=np.uint8)
    target[...,1::2]=src[:Y].reshape(HEIGHT//2,2,WIDTH//2,2)
    target[...,0]=src[Y:Y+Y//4].reshape(HEIGHT//2,1,WIDTH//2)
    target[...,2]=src[Y+Y//4:].reshape(HEIGHT//2,1,WIDTH//2)
    return target.tobytes()

def uyvy_desktop(data):
    """Direct 800x480 packing for the ordinary launcher without numeric packages."""
    if len(data)!=Y*3//2:
        raise ValueError('expected one complete 800x480 I420 snapshot')
    dst=bytearray(2*Y)
    dst[1::2]=data[:Y]
    stride=WIDTH//2
    for start,offset in ((Y,0),(Y+Y//4,2)):
        dst[offset::4]=b''.join(data[i:i+stride]*2 for i in range(start,start+Y//4,stride))
    return bytes(dst)
