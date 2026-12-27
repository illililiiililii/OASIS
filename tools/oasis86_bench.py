"""Review two local copies from independent benchmark media. Never run a device or approve installation."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

from oasis77_field import TARGET, check, parse_sw
import oasis61_field as local

FILES = {'SW':'sw_decode_bench.log', 'AAC':'aac_decode_bench.log'}


def aac(data):
    if not data.endswith(b'\r\n') or re.search(rb'[^\x20-\x7e]',data.replace(b'\r\n',b'')):
        raise ValueError('invalid framing')
    rows=iter(data[:-2].decode('ascii').split('\r\n'))

    def match(pattern):
        found=re.fullmatch(pattern,next(rows,''))
        if not found:
            raise ValueError('incomplete AAC86 run')
        return [int(v) for v in found.groups()]

    stamp=None
    def tick(label):
        nonlocal stamp
        t,=match(re.escape(label)+r' tick=(\d{1,10})')
        if t>0xffffffff or (stamp is not None and ((t-stamp)&0xffffffff)>0x7fffffff):
            raise ValueError('clock reversal')
        stamp=t
        return t

    match('OASIS43 aac_decode_bench NEW')
    tick('BEGIN aac_decode_bench')
    tick('install.a_absent')
    hz,free=match(r'AAC86 scalar fixed 48000 stereo hz=(\d+) frames=96 bytes=62123 free=(\d+)')
    if not 1<=hz<=10**9 or not 16<<20<=free<=0xffffffff:
        raise ValueError('clock or RAM')
    result=dict(frames_per_mode=96,hz=hz,free_at_start=free)
    for mode in ('RAW','ADTS'):
        begin=tick('BEFORE_'+mode)
        total,worst,late,peak,low=match(mode+r' ticks=(\d+) worst=(\d+) over=(\d+) heap_peak=(\d+) free_min=(\d+) PCM_OK')
        wall=(tick('STOP_OK')-begin)&0xffffffff
        if (not 0<worst<=total<=96*worst or worst>60*hz or not 0<=late<=96 or
            total*1000>(wall+2)*hz or
            (late>0)!=(worst*48000>hz*1024) or late*(hz*1024//48000+1)>total or
            total>late*worst+(96-late)*(hz*1024//48000) or
            not 0<peak<=4<<20 or not 0<low<=0xffffffff):
            raise ValueError('inconsistent measurements')
        result[mode]=dict(mean_ms=round(total*1000/(hz*96),4),worst_ms=round(worst*1000/hz,4),
                          decode_x_realtime=round(96*1024*hz/(total*48000),3),
                          over_frame_duration=late,heap_peak=peak,free_min=low,wall_ms=wall)
    tick('RELEASE_OK')
    tick('END OK')
    if next(rows,None) is not None:
        raise ValueError('extra lines')
    return result


def references(profile):
    if profile=='SW':
        return check(TARGET/'SW'/'USB','SW')['files']
    if profile=='AAC':
        from gates45_package import DOC
        return json.loads((DOC/'oasis86/aac.json').read_bytes())['files']
    raise ValueError('unknown profile')


def snapshot(root,profile,pins):
    """A local copy of the complete diagnostic folder or a legacy bare log."""
    path=local._local(root)
    name=FILES[profile]
    entries={p.name for p in path.iterdir()}
    if entries=={name}:
        return local._read(path/name),False
    if entries!={'OASIS43'}:
        raise ValueError('expected one local OASIS43 copy')
    from gates44_media import validate_pins
    p=local._local(path/'OASIS43')/name
    raw=local._read(p)
    key='oasis43/'+name
    if pins[key]==sha256(raw).hexdigest():
        raise ValueError('unused ticket')
    validate_pins(path,{**pins,key:sha256(raw).hexdigest()})
    return raw,True


def sw_costs(data):
    if not data.endswith(b'\r\n') or re.search(rb'[^\x20-\x7e]',data.replace(b'\r\n',b'')):
        raise ValueError('invalid SW framing')
    result=parse_sw(data)
    hz=result['header']['hz']
    for s in result['sessions']:
        row=s['summary']
        if not (0<hz<=10**9 and 0<row['wall_ms']<0x80000000 and
                0<row['free_min']<=0xffffffff and 0<=row['idle_ms']<=0xffffffff and
                0<row['heap_peak_sample']<=row['arena_peak'] and
                1000*sum(row[k] for k in ('dec','uy0','uy1','rgb0','rgb1'))<=(row['wall_ms']+2)*hz):
            raise ValueError('inconsistent SW clock or memory')
        # These are separate measured phases on a single stream. Do not add
        # USB, display, sound or host emulator costs to this estimate.
        s['decode_plus_conversion_ms']={k:round((row[k]+row['dec'])*1000/(row['frames']*hz),3)
                                        for k in ('uy0','uy1','rgb0','rgb1')}
    return result


def review(profile,folder):
    if not __debug__ or profile not in FILES:
        raise ValueError('unknown profile')
    root=local._local(folder)
    paths=[local._local(root/n) for n in ('A','B')]
    if paths[0].samefile(paths[1]):
        raise ValueError('two distinct log copies required')
    pins=references(profile)
    first=snapshot(paths[0],profile,pins)
    if first!=snapshot(paths[1],profile,pins):
        raise ValueError('evidence mismatch')
    data,full=first
    if profile=='SW':
        report=dict(sw_costs(data),copy_checked=True)
    else:
        report=aac(data)
    if any(snapshot(p,profile,pins)!=first for p in paths):
        raise ValueError('changing evidence')
    return dict(benchmark=profile,sha256=sha256(data).hexdigest(),result=report,
                kit_files_verified=full,installation='HOLD')


if __name__=='__main__':
    try:
        if len(sys.argv)<3 or sys.argv[3:] not in ([],['--brief']):
            raise ValueError('unexpected arguments')
        result=review(sys.argv[1],Path(sys.argv[2]))
        if sys.argv[3:]:
            from oasis86_brief import brief
            print(brief(result))
        else:
            print(json.dumps(result,indent=2))
    except (ValueError,AssertionError,LookupError,OSError,StopIteration,ArithmeticError,RuntimeError,TypeError):
        sys.exit('HOLD - invalid or incomplete benchmark evidence')
