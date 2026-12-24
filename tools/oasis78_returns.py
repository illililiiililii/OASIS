"""Full lease timing independent of LCD polling. No frame data or input hashes."""
import json


def reconcile(surface,pictures):
    surface.check_idle()
    if surface.retired!=len(pictures):
        raise ValueError('missing lease')
    rows=[]
    gen=seq=last=0
    addr=None
    for p in pictures:
        g,s=p['generation'],p['seq']
        key=(p['input_pa'],p['output_pa'])
        if g>gen:
            gen,seq,addr=g,0,key
        if not 0<g==gen<=surface.generation or s!=seq+1 or key!=addr:
            raise ValueError('invalid generation or changed pool')
        if (p['outside'] or p['missing'] or p['status'] or not p['fenced']
                or not 0<p['size']==p['consumed']):
            raise ValueError('invalid output')
        stamps=[p[k] for k in ('submit','reply','irq_ack','released')]
        if not 0<stamps[0]<=stamps[1]<=stamps[2]<=stamps[3] or last>stamps[0]:
            raise ValueError('invalid IRQ or ownership order')
        last=stamps[-1]
        seq=s
        rows.append([g,s,*key,*stamps])
    if surface.seq!=(seq if surface.generation==gen else 0):
        raise ValueError('incomplete generation')
    return rows


def save(folder,surface,pictures):
    report=dict(fields=['generation','sequence','in_pa','out_pa','submit','reply','irq','return_tick'],
                frames=reconcile(surface,pictures))
    with (folder/'returns78.json').open('x',encoding='ascii') as f:
        json.dump(report,f,separators=(',',':'))
