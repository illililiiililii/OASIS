"""Reconcile the follow-up manually exercised desktops with sound and picture samples."""
import json
from collections import Counter
from itertools import groupby
from oasis75_route import evidence
from oasis91_meter import ROOT


def rows(name):
    return [json.loads(line) for line in (ROOT / (name+'.out')).read_bytes().splitlines()]


def meter(name):
    samples = rows(name)
    assert all(s.get('e',s.get('evidence')) == evidence(s) for s in samples)
    assert all(s['streams'] and s['android']['music_route']==['a2dp'] for s in samples)
    return dict(samples=len(samples), states=dict(Counter(map(evidence,samples))),
                runs=[(k,len(list(items))) for k,items in groupby(samples,evidence)],
                peak=max(s['peak'] for s in samples))


def session(n, trial):
    audio = rows(f'meter{n}-{trial}')
    times = [s['elapsed'] for s in audio]
    assert all(0 < b-a < 2 for a,b in zip(times,times[1:]))
    labels, live, pictures, displays, inputs, bt = {}, {}, {}, [], [], []
    for ln in (ROOT/f'live{n}.out').read_bytes().splitlines():
        v = ln.split()
        if not v:
            continue
        if v[0] == b'live90':
            assert len(v)==19
            live[float(v[1])] = list(map(float,v[1:]))
            if float(v[1]) == audio[-1]['t']:
                break
        if v[0] == b'pictures91':
            assert int(v[3]) == 0
            pictures[float(v[1])] = int(v[2])
        if v[0] == b'display90':
            displays.append((int(v[2]),int(v[3])))
        if v[0] == b'next-screen-ms':
            inputs.append(int(v[1]))
        if v[0] == b'AA90' and v[1] in (b'frame',b'auth',b'attach'):
            assert v[1] not in labels
            labels[v[1]]=float(v[-1])
        if v[0] == b'A2DP91':
            bt.append(v[1].decode('ascii'))
    assert labels[b'frame'] > labels[b'auth'] > labels[b'attach']
    assert bt[-1]=='open'
    for s in audio:
        r = live[s['t']]
        assert r[9:14] == [1,1,1,0,0] and r[17]==0
        assert (r[2],r[4],pictures[r[0]]) == (s['touch'],s['lcd'],s['pictures'])
    lo, hi = [live[s['t']] for s in (audio[0],audio[-1])]
    stamps = [t for t in live if lo[0]<=t<=hi[0]]
    assert all(0<b-a<6 and pictures[b]>=pictures[a] for a,b in zip(stamps,stamps[1:]))
    seconds = hi[0]-lo[0]
    dec = pictures[hi[0]]-pictures[lo[0]]
    changes = int(hi[4]-lo[4])
    return dict(boot_nav_by_s=next(t for t,v in live.items() if v[9]),
                from_attach_to_aa_s=round(labels[b'frame']-labels[b'attach'],3),
                receiver=bt, inputs_to_change_ms=inputs,
                audio=meter(f'meter{n}-{trial}'), signal_sample_span_s=round(times[-1]-times[0],3),
                live_span_s=round(seconds,3), guest_speed=round((hi[1]-lo[1])/32768/seconds,4),
                process_cpu_core=round((hi[8]-lo[8])/seconds,4), pictures=dec, changes=changes,
                pictures_per_s=round(dec/seconds,3), changes_per_s=round(changes/seconds,3),
                changes_by_poll=[pictures[b]-pictures[a] for a,b in zip(stamps,stamps[1:])],
                all_displayed=sum(c for c,t in displays),all_tk_ms=sum(t for c,t in displays),
                auth=int(hi[10]),release=int(hi[12]),rejected=int(hi[13]),cleanup=0)


def tk_summary(n, cutoff):
    # Keep the comparison reproducible even while the latest desktop runs.
    entries = [line.split() for line in (ROOT/f'live{n}.out').read_bytes().splitlines()
               if line.startswith(b'display90 ') and float(line.split()[1]) <= cutoff]
    assert all(len(row)==4 for row in entries)
    count = sum(int(row[2]) for row in entries)
    ms = sum(int(row[3]) for row in entries)
    return dict(display_clock_limit=cutoff, displayed=count, total_ms=ms, mean_ms=round(ms/count,3))


def report():
    if not __debug__:
        raise ValueError('checks required')
    one, two, final = session(5,1),session(5,2),session(6,2)
    assert one['audio']['runs']==[('quiet',37),('inactive',16),('quiet',62)]
    assert final['receiver']==['closed','open']+['released','closed','open']*2
    assert final['audio']['states']=={'quiet':106} and final['signal_sample_span_s']>98
    return dict(first_reopen=one,second_track=two,final=final,
                tk=[tk_summary(4,1606.35),tk_summary(5,847.47),tk_summary(6,630.68)],
                before_aa=[meter('pre6-1'),meter('pre6-2')])


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
