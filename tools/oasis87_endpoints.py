"""Read-only accounting for the stock .061 PC replay. Never authorizes buffer reuse."""
from collections import Counter


FIELDS=('descriptors','normal','early','dma_true','dma_postable','both_dma_bits',
        'arena_bytes','transfer_commands','pictures','gem_false_at_reply',
        'no_mar83_read_after_poll','no_surface_read_after_poll')


def summarize(rows):
    totals=Counter()
    for row in rows:
        s=row.get('endpoints87')
        if (type(s) is not dict or set(s)!=set(FIELDS) or
                any(type(v) is not int or v<0 for v in s.values())):
            raise ValueError('incomplete endpoint record')
        n=s['descriptors']
        if (n==0 or n!=s['normal']+s['early'] or n!=s['dma_true']+s['dma_postable']
                or not max(0,s['normal']+s['dma_true']-n)<=s['both_dma_bits']<=min(s['normal'],s['dma_true'])
                or not 0<s['transfer_commands']<=n or not s['pictures'] or s['pictures']!=row['retired']
                or any(s[key]>s['pictures'] for key in FIELDS[-3:])):
            raise ValueError('inconsistent descriptor and reply counts')
        totals.update(s)
    if not totals:
        raise ValueError('empty endpoint series')
    return dict(totals)


def evidence(replay):
    # SPRUF98Y 14.4.4.6.7. Count descriptors, not final channel values. CPU
    # output stores are separate and require cache and destination readback.
    totals=Counter()
    for row in replay['qdma']:
        descriptors=0
        for pair,n in row['opt_licfg'].items():
            opt,cfg=(int(k,16) for k in pair.split('/'))
            if type(n) is not int or n<1 or not all(0<=x<=0xffffffff for x in (opt,cfg)):
                raise ValueError('invalid descriptor summary')
            descriptors+=n
            totals['descriptors']+=n
            totals['early' if opt & (1<<11) else 'normal']+=n
            totals['dma_true' if cfg & (1<<8) else 'dma_postable']+=n
            if not (opt & (1<<11)) and cfg & (1<<8):
                totals['both_dma_bits']+=n
        transfers=sum(c.get('transfers',0) for c in row['channels'])
        if descriptors!=transfers:
            raise ValueError('missing DMA configuration')
        if not (len(row['channels'])==4 and len(row['last'])<=4):
            raise ValueError('unexpected QDMA channel count')
        totals['arena_bytes']+=row['traffic'].get('writes_arena_bytes',0)
        if descriptors:
            totals['transfer_commands']+=1
        if row['command']==0x803:
            totals['pictures']+=1
            if not int(row['licfg_reply'],16)&(1<<15):
                totals['gem_false_at_reply']+=1
            s=row['readback']
            if not s['post_poll_mar83']:
                totals['no_mar83_read_after_poll']+=1
            if not s['post_poll_surface']:
                totals['no_surface_read_after_poll']+=1
    if (not totals['descriptors'] or not totals['pictures'] or
            totals['pictures']!=replay['retired'] or not replay['verified']):
        raise ValueError('incomplete surface series')
    return {key:totals[key] for key in FIELDS}
