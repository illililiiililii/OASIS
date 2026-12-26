"""Attribute a partial primary to the OEM source. Keep acquisition independent."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from


def stock85():
    from check79_media import stock_data,resource
    from oasis58_av import bitmap_layout,index_layout
    data=stock_data()[1]
    resource(data)
    ix,_,base,_=index_layout(data)
    lo,hi,*_=bitmap_layout(data,base+unpack_from('<I',data,ix+20*674+16)[0])
    raw=data[lo:hi]
    return b''.join(raw[i:i+1600] for i in range(len(raw)-1600,-1,-1600))


def evidence(pixels,events,frames):
    import array
    digest=sha256(pixels).hexdigest()
    if len(pixels)!=768000 or array.array('H',pixels).count(0xf818)!=360777:
        raise ValueError('unknown stock foreground')
    copy,=[e for e in events if e['kind']=='copy85']
    if copy['src']!=digest or copy['pages']!=188:
        raise ValueError('unknown copy source')
    samples=[e for e in events if e['kind']=='during85']
    if samples and ([e['row'] for e in samples]!=[92,240,409] or
                    any(e['src']!=digest for e in samples)):
        raise ValueError('source changed during sampled DDI writes')
    transitions=[]
    seen=0
    proofs=[e for e in events if e['kind']=='front85']
    fields=[e for e in frames if e['event']=='camera75' and e['seq']<=8]
    if len(proofs)!=16:
        raise ValueError('missing fields')
    for i,(p,f) in enumerate(zip(proofs,fields,strict=True)):
        if (p['seq'],p['edge'])!=(i//2+1,('dma','w1c')[i%2]) or (
                p['seq'],p['edge'],p['tick'])!=(f['seq'],f['edge'],f['tick75']):
            raise ValueError('edge pairing')
        n=p['used']
        if not seen<=n<=len(pixels) or n%2 or (0<n<len(pixels) and p['src']!=digest):
            raise ValueError('source or progress')
        overlay=pixels[:n]+bytes(len(pixels)-n)
        if (sha256(overlay).hexdigest()!=p['sha'] or
                array.array('H',overlay).count(0xf818)!=f['keys']):
            raise ValueError('not a prefix of stock image')
        # The original pages may be repurposed after all 768000 destination
        # bytes match. Report that separately, without requiring source lifetime.
        if n==len(pixels) and p['src']!=digest:
            print('source changed by full destination',p['tick'])
        seen=n
        transitions.append((f['seq'],f['edge'],*divmod(n//2,800),f['keys'],
                            f['video_number'],f['number']))
    if seen!=len(pixels):
        raise ValueError('incomplete presentation')
    return transitions


if __name__=='__main__':
    import sys
    from oasis79_order import read
    from oasis75_camera import acquisition
    events,_,frames=read(Path(sys.argv[1]))
    for row in evidence(stock85(),events,frames):
        print(*row)
    acquisition([r for r in frames if r.get('seq',0)<=8])
    acquisition(frames)
