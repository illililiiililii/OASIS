"""Exact independent .061 map reference from linkE; never accept a crop or a live baseline."""

MAP_RGB = '96902884268eb4822a1defdc7bf1fadb55eb62cb981979e090833a4be5c22858'


def parked_map(*, digest, no_target, overlays, visible, parks, resumes, last_park, last_resume, epoch):
    return (epoch and no_target is True and visible is False and overlays == 0
            and digest == MAP_RGB and parks == resumes+1 and last_park > last_resume)

def valid_transition(row):
    if row.get('event')!='map62-transition':
        return False
    try:
        proof=row['proof']
        if (not isinstance(proof,dict) or proof['epoch'] is not True
                or any(type(proof[k])!=int for k in ('overlays','parks','resumes','last_park','last_resume'))
                or proof['resumes']<0 or proof['last_resume'] < -1):
            return False
        fields=[row[k] for k in ('submit','reply','irq_ack','retired','ticks')]
        return (all(type(t)==int and t>=0 for t in fields)
                and fields==sorted(fields) and parked_map(**proof))
    except (KeyError,TypeError):
        return False
