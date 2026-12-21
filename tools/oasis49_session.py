"""Summarize one complete, clocked physical-phone log. Keep only numerical evidence."""
from ast import literal_eval
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

EVENTS = ('discovery','scalar','bsd','memory_fallback','frame','bgra','goodbye','local_exit','read_deadline','read_cancel','receive_failed',
          'resume_timeout','stop_exit','out_stall','release','fault')
ACTIONS = ('tap','drag','arm','radio','media','dmb','nav','menu','end')
METRICS = ('music_data','music_bytes','guide_data','guide_bytes','music_stop','guide_stop','video_stop',
           'video_start','data_at_last_video_stop','peer_goodbye','peer_goodbye_reply','peer_ping','peer_pong','focus_requests',
           'last_video_start_tick','last_video_stop_tick','first_data_after_stop_tick',
           'loss_attempt','video_data','video_bytes','pcm_queued','pcm_busy','pcm_error',
           'video_codec','video_ack_sent','video_ack_failed','music_ack_sent','music_ack_failed',
           'guide_ack_sent','guide_ack_failed','wave_nonzero','peak_8192_run','touch_down','touch_move','touch_up','touch_failed')


def numeric(stats):
    return {k:v for k,v in stats.items() if type(v) is int and
            (k in METRICS or re.fullmatch(r'dma_nonzero_block_bytes_\d+',k))}


def summarize(raw):
    events={}
    samples=[]
    transfers=[]
    credits=[]
    actions=[]
    cycles=[]
    counters=None
    final=None
    clock=False
    pending=None
    profile=None
    verified=False
    fresh=False
    for line in raw.decode('utf8',errors='replace').splitlines():
        if line.startswith('control directory '):
            if profile:raise ValueError('multiple sessions')
            profile={'live48':'pc4','live49':'trial2'}[line.split()[2].split('-')[0]]
        elif line=='volatile candidate verified':
            verified=True
        elif line=='PC McBSP clock 44100':
            clock=True
        elif line.startswith('AAP counters '):
            counters=literal_eval(line[13:])
            fresh=True
            if pending is not None:
                pending['at_request']=numeric(counters['counts'])
                pending=None
        elif re.match(r'^\d+ \d+ (True|False) ',line):
            sec,tick=map(int,line.split()[:2])
            if fresh and counters and counters['bound']:
                fresh=False
                if cycles and 'clear_tick' in cycles[-1]:
                    cycle=cycles[-1]
                    # Record protocol progress only. It cannot prove LCD content.
                    before=cycle['at_request']
                    after=counters['counts']
                    checks=('video_stop','video_codec','video_data','video_ack_sent')
                    if tick>cycle['clear_tick']:
                        seen=cycle.get('post_clear_first_increase',{})
                        for key in checks:
                            if key not in seen and after.get(key,0)>before.get(key,0):
                                seen[key]=[tick,after[key]]
                        if seen:
                            cycle['post_clear_first_increase']=seen
                        # DATA can precede a delayed STOP. Require fresh DATA
                        # *after* a sampled STOP before flagging a restart.
                        stop=seen.get('video_stop')
                        if stop and 'stop_sample_data' not in cycle:
                            cycle['stop_sample_data']=after.get('video_data',0)
                        boundary=after.get('data_at_last_video_stop')
                        if stop and boundary is not None:
                            cycle['data_at_last_video_stop']=boundary
                        if (stop and len(seen)==len(checks)
                                and after.get('video_data',0)>cycle.get('data_at_last_video_stop',cycle['stop_sample_data'])
                                and 'data_after_stop_tick' not in cycle):
                            cycle['data_after_stop_tick']=tick
                usb=literal_eval(line[line.index('{'):line.index('}')+1])
                transfers.append([usb.get(k,0) for k in
                                  ('read_calls','read_bytes','read_us','read_failed','read_wait_us','write_us')])
                # Old observer builds did not monitor credit calls. Preserve
                # missing counters as null, never infer a failed send.
                credits.append([counters['counts'].get(k) for k in
                                ('video_ack_sent','music_ack_sent','music_bytes')])
                samples.append([sec,tick,*[counters['counts'].get(k,0) for k in
                               ('video_data','music_data','pcm_queued','pcm_busy','wave_nonzero')]])
            for tag in EVENTS:
                if "'"+tag+"'" in line:events.setdefault(tag,[sec,tick])
        elif line.startswith('operator ') and line.split()[1] in ACTIONS:
            actions.append([line.split()[1],int(line.split()[2])])
        elif line.startswith('rear '):
            _,idx,tick=line.split()
            pending=dict(index=int(idx),rear_tick=int(tick))
            cycles.append(pending)
            fresh=False
        elif line.startswith('clear '):
            _,idx,tick=line.split()
            if not cycles or cycles[-1]['index']!=int(idx):raise ValueError('unmatched clear')
            if pending or 'clear_tick' in cycles[-1] or int(tick)<cycles[-1]['rear_tick']:
                raise ValueError('invalid clear')
            cycles[-1]['clear_tick']=int(tick)
            fresh=False
        elif line.startswith('final '):
            fields=line.split()[1:]
            if len(fields)!=4 or any(v not in ('True','False') for v in fields):
                raise ValueError('invalid final state')
            final=[v=='True' for v in fields]
    if not (profile and clock and verified and counters and counters['bound'] and final):
        raise ValueError('missing clock, candidate, counters or final state')
    spans=[]
    for row in counters['recent']+([counters['pending']] if counters['pending'] else []):
        if row['end'] not in ('stop','restart','open'):raise ValueError('invalid interval')
        spans.append(dict(end=row['end'],**{k:int(row[k]) for k in
                     ('guest_ticks','host_ms','music_packets','music_bytes')}))
    # Bound the active interval by observations. Never infer a STOP or the
    # rear-clear timestamp from a poll, and exclude statistics after takeover.
    window=None
    active=[i for i,s in enumerate(samples) if s[2] and s[3]
            and (not cycles or s[1]<cycles[0]['rear_tick'])]
    if len(active)>1:
        lo,hi=active[0],active[-1]
        delta=[b-a for a,b in zip(samples[lo],samples[hi])]
        usbs=[b-a for a,b in zip(transfers[lo],transfers[hi])]
        window=dict(from_sample=lo,to_sample=hi,host_seconds=delta[0],guest_ticks=delta[1],
                    video_data=delta[2],music_data=delta[3],queued=delta[4],busy=delta[5],
                    wave_nonzero=delta[6],reads=usbs[0],read_bytes=usbs[1],read_us=usbs[2],
                    read_failed=usbs[3],read_wait_us=usbs[4],write_us=usbs[5])
        if credits[lo][1] is not None and credits[hi][1] is not None:
            # A periodic snapshot can fall between dispatch and ACK return.
            # Preserve both endpoints so a delta discrepancy can be audited.
            window['music_ack_at_samples']=[credits[lo][1],credits[hi][1]]
            for j,name in enumerate(('video_ack_sent','music_ack_sent','music_bytes')):
                if credits[lo][j] is not None and credits[hi][j] is not None:
                    window[name]=credits[hi][j]-credits[lo][j]
    return dict(profile=profile,log_sha256=sha256(raw).hexdigest(),clock_hz=44100,
                first_sample_wall_s_guest_tick=events,actions=actions,rear=cycles,
                columns=['host_s','guest_ticks','video_data','music_data','pcm_queued','pcm_busy','wave_nonzero'],
                active_window=window,samples=samples,totals=numeric(counters['counts']),loss_intervals=spans,
                discovery_frame_destroyed_listener=final)


if __name__=='__main__':
    print(json.dumps(summarize(Path(sys.argv[1]).read_bytes()),indent=2))
