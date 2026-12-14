"""Validate stored ARM session counters and print medians. No credentials or device access."""
from pathlib import Path
import argparse
import json
from statistics import median
from collections import Counter


def summarize(path):
    header, *rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert header['input'] == '2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50'
    assert header['pe'] in (
            'bf6ab7a24754b679368e0839eb17aa043303db3697a399baa15468d86b754f76',
            '7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3')
    assert header['provider'] == '321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513'
    assert rows and len(header['sizes']) == 12
    print(path.name,hex(header['address']),len(rows))
    for mode,count in Counter(row['mode'] for row in rows).items():
        subset = [row for row in rows if row['mode']==mode]
        assert len({r['hash'] for r in subset}) == len({r['dll'] for r in subset}) == 1
        for r in subset:
            assert r['presented'] == (11 if mode.startswith('revoke') else 12)
            assert len(r['ack_ms']) == len(r['frame_cpu_ns']) == 12
            assert r['stages']['i30_video_push_calls'] == 12
            assert r['elf_left'] == 0 and r['vid1_open_attempts'] == int(mode == 'vid')
            assert r['ff_frames'] == (12 if mode in ('ff','vid','no-provider','planar','lost','revoke','revoke-planar') else 0)
            assert r['packed'] == (12 if mode in ('ff','vid','lost','revoke') else 0)
            assert len(r['provider_ns']) == (0 if mode in ('gdi','neon','no-provider') else 12)
            if r['ff_frames']:
                assert r['au_copy'] == sum(header['sizes']) and r['stages']['decoder_step_calls'] == 12
            if r['packed']:
                assert r['stages']['decoder_pack_calls'] == 12
        def m(metric):
            return round(median(metric(r) for r in subset),2)
        print(mode,count,m(lambda r:12000/sum(r['ack_ms'])),m(lambda r:sum(r['ack_ms'])/12),
              m(lambda r:sum(r['frame_cpu_ns'])/12e6),m(lambda r:r['local_peak']),
              m(lambda r:sum(r['provider_ns'])/12e6),
              *[m(lambda r:r['stages'].get(k,0)/12e6) for k in
                ('h264bsdDecode','decoder_step','decoder_pack','br_ssl_engine_recvrec_ack','read_link')])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path,nargs='+')
    if not __debug__:
        p.error('Assertions required')
    print('mode runs ack_fps ack_ms cpu_ms peak_B provider_ms bsd_ms av_ms pack_ms tls_record_ms read_ms')
    for path in p.parse_args().results:
        summarize(path)
