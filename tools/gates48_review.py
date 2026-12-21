"""Read one copied Gate 0 log. Emit only fixed names, numeric measurements and flags."""
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from gates47_results import compare_bytes


def numeric(line,keys):
    out={}
    for key in keys.split():
        hits=re.findall(r'(?:^| )'+key+r'=([^ ]+)',line)
        if not hits:continue
        if len(hits)!=1 or not re.fullmatch(r'-?[0-9]{1,20}',hits[0]):
            raise ValueError('invalid measurement')
        out[key]=int(hits[0])
    return out


def review(data):
    if not __debug__:raise RuntimeError('assertions required')
    if not 0<len(data)<=1048576 or re.search(rb'[^\x20-\x7e]',data.replace(b'\r\n',b'')):
        raise ValueError('invalid log framing')
    marker=re.fullmatch(rb'OASIS43 gate0_probe NEW\r\nBEGIN gate0_probe tick=\d+\r\n'
                        rb'FAIL install\.a_(present|unknown) tick=\d+\r\n',data)
    if marker:
        return dict(status='STOP',marker=marker[1].decode('ascii'),installation='HOLD',
                    flags=['stop_media_tests_keep_state'])
    report=compare_bytes(data)
    rows=data.decode('ascii').splitlines()
    def positions(prefix):
        return [i for i,s in enumerate(rows) if s.startswith(prefix+' ')]
    def one(prefix):
        i,=positions(prefix)
        return i
    def measurement(prefix,keys):
        if not positions(prefix):return {}
        return numeric(rows[one(prefix)],keys)
    start,end=positions('CLOCK')
    scan=one('BEFORE_APP_SCAN')
    summary=one('APP_SUMMARY')
    if not (one('OASIS43')==0 and one('BEGIN')==1 and one('install.a_absent')==2 and
            start==3 and start<one('BEFORE_PROCESS_SNAPSHOT')<scan<summary<end==len(rows)-2 and
            one('END')==end+1):
        raise ValueError('unexpected acquisition sequence')
    for tag in ('APP','CREDENTIAL_NAME','UNREAD'):
        if any(not scan<i<summary for i in positions(tag)):
            raise ValueError('inventory outside scan')
    flags=[]
    if report['status']!='OK':flags.append('partial')
    if not report['match_119']:flags.append('stock_inventory_unconfirmed')
    if positions('UNREAD'):flags.append('unread_files')
    if report['credential_name_count']:flags.append('credential_names_present')
    snap=measurement('SNAPSHOT','count explorer_seen')
    explorer=snap.get('explorer_seen')==1
    if not explorer:flags.append('explorer_not_observed')
    if any(' unstable' in rows[i] for i in positions('TIMER')):flags.append('qpc_unstable')
    if snap.get('count')!=len(positions('PROCESS')):flags.append('process_count_mismatch')
    for tag,keys in [('CPU','arch count type'),('OS','major minor'),('TIMER','probe_quantum_ms qpc_hz')]:
        if len(measurement(tag,keys))!=len(keys.split()):flags.append(tag.lower()+'_incomplete')
    clock=[]
    for i in (start,end):
        a=numeric(rows[i],'tick year month day hour minute second ms bias_minutes')
        if not 0<=a['tick']<=0xffffffff or not 0<=a['ms']<1000:raise ValueError('clock')
        try:
            t=datetime(*(a[k] for k in 'year month day hour minute second'.split()),a['ms']*1000)
        except ValueError:
            t=None
        clock.append((t,a))
    (t0,a),(t1,b)=clock
    period=(b['tick']-a['tick'])&0xffffffff
    delta=None if not (t0 and t1) else int((t1-t0).total_seconds()*1000)
    if not t0 or not t1 or min(t0.year,t1.year)<2020:flags.append('utc_invalid_or_unset')
    if delta is not None and delta<0:flags.append('utc_backwards')
    if delta is not None and abs(delta-period)>2000:flags.append('clock_step_or_tick_disagreement')
    volumes={}
    for label in ('DiskA','DiskA2','DiskA3','DiskB'):
        token='VOLUME \\'+label+'\\'
        values=measurement(token,'block available total free')
        volumes[label]=values
        if 'total' not in values or 'free' not in values or 'block' not in values:
            flags.append(label+'_incomplete')
        elif not 0<=values.get('available',0)<=values['free']<=values['total']:
            flags.append(label+'_inconsistent')
    memory=measurement('MEM','physical available load')
    ramfs=measurement('RAMFS','bytes free')
    for name,x,cap,free in [('ram',memory,'physical','available'),('ramfs',ramfs,'bytes','free')]:
        if cap not in x or free not in x or not 0<=x[free]<=x[cap]:
            flags.append(name+'_incomplete_or_inconsistent')
    return dict(sha256=report['sha256'],status=report['status'],installation='HOLD',
                marker='reported_absent',flags=flags,
                stock={k:report[k] for k in ('match_119','rb_hash_match','manager_hash_match',
                       'manager_a009','extra_count','credential_name_count','placement')},
                missing_count=len(report['missing']),changed_count=len(report['changed']),
                explorer_seen=explorer,processes=snap.get('count'),memory=memory,ramfs=ramfs,volumes=volumes,
                cpu=measurement('CPU','arch page count type level revision neon_os'),
                os=measurement('OS','major minor build'),screen=measurement('SCREEN','width height'),
                timer=measurement('TIMER','probe_quantum_ms qpc_hz min_observed_ticks'),
                utc_years=[a['year'],b['year']],bias_minutes=b.get('bias_minutes'),
                elapsed_ms=period,utc_elapsed_ms=delta,time_source='unverified')


if __name__=='__main__':
    try:
        if len(sys.argv)!=2:raise ValueError()
        with Path(sys.argv[1]).open('rb') as f:
            result=review(f.read(1048577))
    except (OSError,ValueError,IndexError,KeyError,AssertionError,RuntimeError,OverflowError):
        print(json.dumps(dict(status='invalid_or_incomplete_log',installation='HOLD')))
        sys.exit(1)
    print(json.dumps(result,indent=2))
    sys.exit(3 if result['status']=='STOP' else 2 if result['flags'] else 0)
