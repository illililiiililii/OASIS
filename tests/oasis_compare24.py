"""Compare three isolated .061 ARM/DSP JSON runs without any guest or device."""
import argparse
import json
from pathlib import Path


def compare(base, delayed, neutral):
    def require(ok, what):
        if not ok:
            raise ValueError(what)

    require(base['delay_reads']==neutral['delay_reads']==0 and delayed['delay_reads']==3
            and not (base['neutral_control'] or delayed['neutral_control'])
            and neutral['neutral_control'], 'wrong experiment')
    expected = [r['input_sha256'] for r in base['records']]
    for run in (base, delayed, neutral):
        require(run['verified'] and run['retired']==len(expected)==len(run['arm_progress'])
                and run['bridge_sha256']==base['bridge_sha256']
                and run['engine_sha256']==base['engine_sha256']
                and run['frames']==base['frames']
                and [r['input_sha256'] for r in run['records']]==expected
                and [r['owner'] for r in run['owners']]==['AA','DMB','AA']
                and [r['retired'] for r in run['owners']]==[run['frames']+1,run['frames']+3,len(expected)]
                and [r[::2] for r in run['stock_commands']]==[r[::2] for r in base['stock_commands']],
                'incompatible owners, inputs, firmware or transfer counts')
        rows = [q for q in run['qdma'] if q['command']==0x803]
        require(len(rows)==len(expected), 'missing observations')
        for index, (r,q) in enumerate(zip(run['records'],rows)):
            require(r['fenced'] and r['seq']==index+1 and not r['status']
                    and not r['missing'] and not r['outside'] and r['size']==r['consumed']
                    and r['arm_steps']>0 and run['arm_progress'][index][0]==index+1
                    and run['arm_progress'][index][3]>0,'surface')
            require(q['pending']==15 and not any(q['outstanding_delay'])
                    and q['counts']['status_reads']==(160 if run['delay_reads'] else 67)
                    and q['counts']['clear_writes']==64 and len(q['channels'])==4
                    and all(c['transfers']==c['cleared']==n
                            and c.get('deferred',0)==n*run['delay_reads']
                            and not c.get('already_pending') and not c.get('cleared_before_visible')
                            for c,n in zip(q['channels'],(31,31,1,1))), 'QDMA observation')
            if not run['neutral_control'] or index not in (run['frames']+1,run['frames']+2):
                require(r['packed_sha256']==base['records'][index]['packed_sha256'],'pixel divergence')
    for run in (base,delayed):
        outputs = run['owners'][1]['outputs']
        require(len(outputs)==2 and all(p['constant'] and p['prefix']=='80008000'
                and not p['matches_unadjusted'] for p in outputs),'stock DMB pattern')
    a,b = neutral['owners'][1]['outputs']
    require(a['constant'] and a['prefix']=='80108010' and b['matches_unadjusted']
            and not b['constant'], 'neutral control')
    return dict(verified=True, submissions_per_run=len(expected), status_reads=[67,160],
                scope='PC .061 800x480 synthetic AU, no physical release or DMB reception proof')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('base','delayed','neutral'):
        p.add_argument(name,type=Path)
    opts = p.parse_args()
    print(json.dumps(compare(*(json.loads(f.read_bytes()) for f in
                               (opts.base, opts.delayed, opts.neutral))),indent=2))
