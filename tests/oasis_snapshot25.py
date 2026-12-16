"""Offline cross-check for the same asynchronous reverse trial in three read modes."""
from argparse import ArgumentParser
from pathlib import Path
import json


def require(test, label):
    if not test:
        raise ValueError(label)


def verify(base, audited, reused):
    result = []
    hashes = []
    for mode, info in enumerate((base, audited, reused)):
        require(info['verified'] and info['independent_dsp'] and info['released'] and info['tls']
                and info['acks']==info['sent']==8 and info['retired']==9
                and info['received']==info['acknowledged']==info['irq26']==15, 'transport')
        for key in ('transactions','stream_sha256','usb_sha256','engine_sha256','gop'):
            require(info[key]==base[key],key)
        rows = info['observations']
        pics = info['pictures']
        require(len(pics)==9 and len(rows)==8, 'missing rows')
        for seq, p in enumerate(pics):
            for k in ('input_sha256','packed_sha256','au','consumed','token_pa','output_pa'):
                require(p[k]==base['pictures'][seq][k],f'{seq} {k}')
            require(p['fenced'] and not p['outside'] and not p['missing']
                    and p['submit']<p['reply']<=p['irq_ack']<=p['released']<=rows[p['au']-1]['ticks'],
                    'release order')
        for i,row in enumerate(rows):
            require(row['ack']==i+1 and row['reference']==base['observations'][i]['reference'],
                    'ACK or reference mismatch')
            require(row['rgb']==base['observations'][i]['rgb'],f'LCD at ACK {i+1}')
            if i!=2:
                require(row['rgb']==row['reference']['rgb'] and len(row['planes'])==1
                        and row['planes'][0]['vid']==2
                        and row['planes'][0]['uyvy']==row['reference']['uyvy'], 'unexpected overlay')
        camera = [e for e in info['reverse']['events'] if e['event']=='camera-visible']
        require(len(camera)>=2 and info['reverse']['state']=='complete','no camera')
        if not mode:
            require('snapshot_audit' not in info, 'cached baseline')
            continue
        data = info['snapshot_audit']
        require(not data['fallbacks'] and data['hits'] and data['changes']
                and sum(data['sizes'].values())==data['hits']+data['misses'], 'read accounting')
        require((data['compared']>=2*len(camera)+len(rows) if mode==1 else data['compared']==0),
                'reference capture accounting')
        frames = {e['number']:e['rgb'] for e in camera}
        require(len(frames)==len(set(frames.values()))==len(camera)
                and not set(frames.values()).intersection(r['rgb'] for r in rows), 'camera alias')
        hashes.append(frames)
        result.append(dict(camera_samples=len(camera), **data))
    shared = sorted(hashes[0].keys() & hashes[1].keys())
    require(shared and all(hashes[0][n]==hashes[1][n] for n in shared),
            'no shared camera sample or inconsistent full RGB')
    return dict(verified=True, runs=result, common_camera_numbers=shared,
                matching_camera_numbers=[n for n in shared if hashes[0][n]==hashes[1][n]])


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('base','audit','reuse'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(*(json.loads(f.read_bytes()) for f in
                              (args.base,args.audit,args.reuse))),indent=2))
