"""Diagnose missed rear edges while retaining the full LCD acceptance gate."""
from pathlib import Path
from hashlib import sha256
from check83_window import summary, resolve
from check81_composition import validate_app
from oasis79_order import read
from oasis75_camera import acquisition


def prefix(pixels,keys):
    if len(pixels)!=768000 or not 0<=keys<=360777:
        raise ValueError('unverified primary')
    # Only test the exact horizontal row frontier, never approximate torn writes.
    n=0
    for y in range(481):
        if n==keys:
            yield y,sha256(pixels[:1600*y]+bytes(1600*(480-y))).hexdigest()
        if y<480:
            n+=sum(pixels[x:x+2]==b'\x18\xf8' for x in range(y*1600,(y+1)*1600,2))
        if n>keys:
            break


def diagnose(folder):
    events,_,frames=read(folder)
    phases=summary(events,frames[1]['ticks'])
    for phase in phases.values():
        calls=phase.pop('lookups')
        if calls.get('calls') or calls.get('returns') or 'inclusive_units' in calls:
            phase['symbols'],phase['comparisons']=resolve(calls)
    print(phases)
    chars=[e for e in events if e['kind']=='chars84']
    if chars:
        if [e['stage'] for e in chars]!=['lead','position']:
            raise ValueError('missing CRT phase')
        for e in chars:
            row=e['counts']
            if (e['pending'] or row.get('outside') or row.get('entered',0)!=row.get('returned',0)
                    or not 0<=row.get('max',0)<=row.get('elapsed',0)<=phases[e['stage']]['units']):
                raise ValueError('incomplete or overlapping CRT calls')
            print('paired',e['stage'],row)
    for e in events:
        if e['kind']=='dispatch84':
            if e['overflow']:
                raise ValueError('truncated events')
            print(e['stage'],e['events'])
        if e['kind']=='profile84':
            print(e['stage'],e['frequency'][:8],e['times'][:8])
    fields=[e for e in frames if e['event']=='camera75' and e['seq']<=8]
    proofs=[e for e in events if e['kind']=='primary84']
    if folder.name.startswith(('profile84','exact84')) and len(proofs)!=16:
        raise ValueError('missing primary captures')
    if proofs:
        from check79_media import stock_data,resource
        from oasis58_av import bitmap_layout,index_layout
        from struct import unpack_from
        data=stock_data()[1]
        resource(data)
        ix,_,base,_=index_layout(data)
        lo,hi,*_=bitmap_layout(data,base+unpack_from('<I',data,ix+20*674+16)[0])
        raw=data[lo:hi]
        pixels=b''.join(raw[i:i+1600] for i in range(len(raw)-1600,-1,-1600))
        found={}
        for e,p in zip(fields,proofs,strict=True):
            if (e['seq'],e['edge'])!=(p['seq'],p['edge']):
                raise ValueError('unpaired edge')
            k=e['keys']
            if k not in found:
                found[k]=dict(prefix(pixels,k))
            if found[k].get(p['filled'])!=p['sha']:
                raise ValueError(('unrecognised primary',e['seq'],e['edge'],k))
            print(e['seq'],e['edge'],p['filled'],k,True)
    for e in fields:
        if e['number'] is None and e['keys']:
            print('unverified',e['tick75'],e['edge'],e['keys'],e['expected'],e['video_number'])
    acquisition([r for r in frames if r.get('seq',0)<=8])
    acquisition(frames)
    print(validate_app(folder)['copy_ticks'])


if __name__=='__main__':
    import sys
    diagnose(Path(sys.argv[1]))
