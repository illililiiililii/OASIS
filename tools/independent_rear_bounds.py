"""Bound UART markers by pre-recorded host LCD samples; no private payload export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('serial',type=Path);p.add_argument('samples',type=Path);p.add_argument('report',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=a.serial.read_bytes();src=a.samples.read_bytes();samples=[json.loads(x) for x in src.splitlines()]
    old=json.loads(a.report.read_text(encoding='utf-8-sig'))
    if old['uart']!=sha256(raw).hexdigest() or old['samples']!=sha256(src).hexdigest():raise ValueError('unmatched source hashes')
    markers={'on':b'E0 03 95 04 00 0A 0A','yielded':b'i30 CE projection yielded',
             'driver':b'ShowCameraInput REARVIEW_STATUS==> (1)','closed':b'FF10: closed'}
    results=[]
    for obs in old['observations']:
        start=obs['host_button_s'][0];end=obs['host_button_s'][2];offsets=obs['uart_offsets'];bounds={}
        for name,token in markers.items():
            pos=offsets[name]
            if raw[pos:pos+len(token)]!=token:raise ValueError('marker mismatch')
            before=[x['t'] for x in samples if x['uart']<=pos and x['t']>=start-10]
            after=[x['t'] for x in samples if x['uart']>=pos+len(token) and x['t']<=end+10]
            bounds[name]={'uart_offset':pos,'earliest_host_minus_button_start':max(before)-start if before else None,
                          'latest_host_minus_button_start':min(after)-start if after else None}
        results.append({'button_interval':obs['host_button_s'][:2],'marker_sample_bounds':bounds,
                        'first_camera_sample_bounds_s':obs['first_sample_s'],'rear_frames':obs['rear'],
                        'second_sample_gap_s':obs['second_gap_s']})
    with a.output.open('x',encoding='utf-8') as f:
        json.dump({'scope':'host file-size sampling bounds for UART visibility, not actual event time',
                   'uart_sha256':old['uart'],'samples_sha256':old['samples'],'observations':results},f,indent=2);f.write('\n')


if __name__=='__main__':main()
