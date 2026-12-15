"""Read-only derivation of ordered evidence from existing guest15b capture."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--guest',type=Path,required=True);a=p.parse_args()
s=a.guest/'virtual-phone.serial.log'; j=a.guest/'virtual-phone.dsp15.jsonl'
raw=s.read_bytes(); events=[json.loads(x) for x in j.read_text(encoding='utf-8').splitlines()]
lines=raw.decode('utf-8',errors='replace').splitlines()
def line(needle,start=0):
 return next(i for i,l in enumerate(lines,1) if i>start and needle in l)
boot=line('RDRV_DSP_InitShuttle:: ARM11 timed out'); tdmb=line('StartUp TDMB',boot)
version=line('DSP Version FAILED',tdmb); aa=line('i30 DSP buffers quarantined',version); ff=line('FF10: opened scalar',aa)
submit=next(e for e in events if e['event']=='submit' and e.get('cmd')=='0xa00')
missing=next(e for e in events if e['event']=='mapping' and e.get('missing') is True and e.get('alias')==2)
result=next(e for e in events if e['event']=='init-result')
assert boot<tdmb<version<aa<ff and submit['shared_by_alias']==['set','set','null'] and missing['ticks']>=submit['ticks']
print(json.dumps({'serial_sha256':hashlib.sha256(raw).hexdigest(),'trace_sha256':hashlib.sha256(j.read_bytes()).hexdigest(),'serial_line_numbers':{'alive_timeout':boot,'tdmb_start':tdmb,'tdmb_version_failure':version,'aa_quarantine':aa,'ff10_open':ff},'submit':submit,'active_mapping':missing,'init_result':result,'scope':'recorded emulator only; line order is not a wall-clock latency'},indent=2))
