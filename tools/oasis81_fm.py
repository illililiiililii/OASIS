"""Explain one observed FM race. Never replace the live or offline fail verdict."""
from oasis68_planes import TRANSITION72


def correlate(events):
    failed=[i for i,x in enumerate(events)
            if x['event']=='unverified-transition' and x.get('owner')=='fm']
    if len(failed)!=1 or failed[0]<1:
        raise ValueError('expected one unresolved FM boundary')
    i=failed[0]
    block=events[i-1:i+6]
    if [x['event'] for x in block]!=['layers','unverified-transition','stock-intermediate73',
                                     'layers','row-comparison68','fm-transition','stock-delta73']:
        raise ValueError('unmatched paint witnesses')
    before,early,strip,after,rows,full,delta=block
    for p,h in ((before,early),(after,full)):
        lcd=h['lcd72']
        if not (p['ticks']==h['ticks'] and p['pictures']==h['pictures'] and
                p['ack']+1==h['ack'] and p['primary']==p['lcd']==lcd['lcd_rgb'] and
                h['phase72']==h['owner']=='fm' and h['planes']==lcd['overlays']==0 and
                lcd['visible'] is False and 'vid' not in lcd and
                h['submit72']<h['reply72']<=h['irq72']<=h['retired']<=h['ticks']):
            raise ValueError('ownership or timing mismatch')
    if not (early['epoch72']==full['epoch72'] and early['seq']+1==full['seq'] and
            early['ack']+1==full['ack']==rows['seq']==delta['ack'] and
            early['ticks']<strip['ticks']<full['ticks']<=delta['ticks'] and
            before['lcd']==strip['lcd']==TRANSITION72!=after['lcd'] and
            rows['ticks']==full['ticks'] and rows['other_bands69']==[[123,172]] and
            rows['band123_172_delta72']==delta['box']==[300,123,502,172] and
            early['no_target72'] is False and full['no_target72'] is True):
        raise ValueError('not the early stock FM sequence')
    return dict(unresolved_ack=early['ack'],epoch=early['epoch72'],
                to_strip_ticks=strip['ticks']-early['ticks'],
                to_body_ticks=full['ticks']-early['ticks'],delta=delta['box'])


if __name__=='__main__':
    import json,sys
    from pathlib import Path
    print(correlate([json.loads(s) for s in Path(sys.argv[1]).read_bytes().splitlines()]))
