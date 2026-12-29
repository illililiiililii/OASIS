"""Disjoint wall samples for a private, offline PC50. Never profile a user's process."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

WORK=Path(__file__).resolve().parents[2]/'Workspace/astra92'


def region(stack):
    # Prefer the innermost owner on callback re-entry. No double counting.
    for f in reversed(stack):
        if 'LcdDisplay.capture_rgb' in f:
            return 'lcd'
        if 'KernelRun.poll_irq' in f:
            return 'irq'
        if 'GuestExceptions.' in f or '__hook_intr_cb' in f:
            return 'exception'
        if 'WindowedRun.poll_devices' in f or '.StandbyGuest.poll_devices' in f:
            return 'io'
        if 'KernelRun.service_block' in f:
            return 'clock'
        if 'BlockClock.map_mmc' in f:
            return 'mmc'
        if 'BlockClock.map_gptimer' in f:
            return 'gptimer'
        if '.__mmio_map_' in f or f in ('KernelRun.write_mmio','KernelRun.read_mmio'):
            return 'mmio'
        if '.__hook_code_cb' in f or '.__hook_insn_invalid_cb' in f:
            return 'code'
        if 'uccallback.' in f:
            return 'callback'
        if f=='Uc.emu_start':
            # Includes native JIT, translation and C helpers. Never equate
            # this with pure ARM instruction execution.
            return 'engine'
        if f.startswith(('PyFat.','PyFatFS.','FatIO.','Partition.')):
            return 'fat'
        if f=='WindowedRun.run_window':
            return 'window'
        if f=='machine':
            return 'prepare'
        if f in ('_find_and_load','_load_unlocked'):
            return 'imports'
        if f in ('panels','audit','Image.save'):
            return 'audit'
    return 'other'


def collect(text,attempts):
    counts=Counter()
    owners=set()
    for row in text.splitlines():
        trace,raw=row.rsplit(' ',1)
        frames=trace.split(';')
        if (len(frames)<2 or not re.fullmatch(r'tid:\d+',frames[0])
                or not raw.isdecimal() or int(raw)<=0):
            raise ValueError('invalid stack sample')
        owners.add(frames[0])
        names=[s.rsplit(':',2)[-2] if ':' in s else s for s in frames[1:]]
        counts[region(names)]+=int(raw)
    if len(owners)!=1 or not 0<counts.total()<=attempts:
        raise ValueError('single guest thread required')
    return counts


def analyze(number):
    if not __debug__ or number not in ('8','9'):
        raise ValueError('reviewed offline panels only')
    path=WORK/('full92p'+number)
    data=path.with_suffix('.out').read_text(encoding='utf8')
    assert 'user power off volatile' in data and data.count('panel92 {')==7
    assert 'phone92 claimed' not in data and 'A2DP91 open' not in data
    assert 'Collapsed stack output written' in data
    script=path.with_suffix('.ps1').read_text(encoding='utf8')
    assert 'profiling.sampling run' in script and '-m check92_current '+number+' bt-guide' in script
    m=re.search(r'Captured ([0-9,]+) samples in ([0-9.]+) seconds',data)
    attempts,wall=int(m[1].replace(',','')),float(m[2])
    raw=path.with_suffix('.stacks').read_bytes()
    counts=collect(raw.decode('utf8'),attempts)
    ok=counts.total()
    assert all(counts[k] for k in ('engine','lcd','exception','clock','irq','fat'))
    profile=WORK/('panel'+number)/'current92.json'
    result=json.loads(profile.read_bytes())
    assert result['edition']=='bt-guide' and result['before']==result['after']
    assert result['second']['number']==int(number)
    panel=json.loads(profile.with_name('results.json').read_bytes())
    runtime=panel['ready_s']+sum(step['elapsed_s'] for step in panel['runs'])
    assert runtime<wall and result['second']['start_to_ready']==panel['ready_s']
    assert ('Interrupted by user.' in data)==(number=='9')
    return dict(number=int(number),blocking='--blocking' in script,collector_s=wall,
                guest_run_s=round(runtime,4),other_wall_s=round(wall-runtime,4),
                collector_interrupted_after_guest=number=='9',
                diff_pixels=[r['changed'] for r in result['changes']],
                sha256=sha256(raw).hexdigest(),panel_sha256=sha256(profile.read_bytes()).hexdigest(),
                attempted=attempts,observed=ok,missing=attempts-ok,
                missing_pct=round(100*(attempts-ok)/attempts,3),
                missing_s=round(wall*(attempts-ok)/attempts,3),
                ranked=[dict(region=k,n=v,observed_pct=round(100*v/ok,3),
                             collector_pct=round(100*v/attempts,3),sample_s=round(v*wall/attempts,3))
                        for k,v in counts.most_common()])


if __name__=='__main__':
    print(json.dumps(analyze(*sys.argv[1:]),indent=2,allow_nan=False))
