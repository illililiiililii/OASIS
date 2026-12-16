"""Compare verified synthetic stream runs by input, pixels, and DSP events."""
import argparse,json,statistics,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('patched',type=Path);a=p.parse_args()
x,y=[json.loads((d/'stream.json').read_text(encoding='utf8')) for d in (a.baseline,a.patched)]
if not (x.get('verified') and y.get('verified')):raise ValueError('unverified run')
fields=('usb_sha256','engine_sha256','stream_sha256','transactions','irq26','acknowledged','received','retired','acks','startup_retries')
equal={k:x.get(k)==y.get(k) for k in fields}
for listname,key in [('observations','rgb'),('timing','h264_sha256')]:equal[listname+'_'+key]=[r.get(key) for r in x[listname]]==[r.get(key) for r in y[listname]]
if not all(equal.values()):raise ValueError('input or required output mismatch: '+str(equal))
def row(z):
 vals=sorted(t['ack_ms'] for t in z['timing'][1:]);wall=z['host_between_acks'];n=z['acks'];pictures=[p['host_dsp_ns']/1e6 for p in z['pictures'] if p['au']>1]
 return {'acks':n,'lcd_distinct':len({r['rgb'] for r in z['observations']}),'host_ack_per_s':(n-1)/wall['wall_seconds'],'host_ack_median_ms':statistics.median(vals),'host_ack_p95_nearest_rank_ms':vals[(95*len(vals)+99)//100-1],'host_ack_max_ms':max(vals),'host_dsp_median_ms':statistics.median(pictures),'process_cpu_per_wall':wall['process_cpu_seconds']/wall['wall_seconds'],'rss_peak_sampled_bytes':wall['peak_sampled_rss_bytes'],'irq26':z['irq26'],'retired':z['retired'],'reverse_state':z.get('reverse',{}).get('state')}
print(json.dumps({'scope':'single paired sequential runs; host ACK throughput, not direct physical display FPS; output and cycle equalities required','equal':equal,'baseline_sha256':hashlib.sha256((a.baseline/'stream.json').read_bytes()).hexdigest(),'patched_sha256':hashlib.sha256((a.patched/'stream.json').read_bytes()).hexdigest(),'baseline':row(x),'patched':row(y)},indent=2))
