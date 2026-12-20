"""Summarize the local A008 trials without exporting phone data or credentials."""
from ast import literal_eval
from hashlib import sha256
import json
from statistics import median
import pefile

from oasis40_package import SERVICE_ROOT as ROOT, SERVICE_WORKER, WORKER, NEW, SERVICE, DRIVER


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pe(worker, expected):
    path = worker / 'i30usb.dll'
    assert digest(path) == expected[DRIVER]
    with pefile.PE(str(path), fast_load=True) as image:
        return dict(file_bytes=path.stat().st_size, image=image.OPTIONAL_HEADER.SizeOfImage,
                    writable={s.Name.rstrip(b'\0').decode(): s.Misc_VirtualSize for s in image.sections
                              if s.Characteristics & 0x80000000})


def cost(name):
    path = ROOT / name
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    out = dict(log=digest(path))
    for key in ('before', 'after'):
        rows = [literal_eval(line.split(' ', 1)[1]) for line in lines if line.startswith(key + ' [')]
        assert len(rows) == 5 and len(set(tuple(r[:3]) for r in rows)) == 1
        out[key] = dict(session=rows[0][0], live=rows[0][1], peak=rows[0][2],
                        config_to_auth_ms=[r[3] for r in rows], hello_to_auth_ms=[r[4] for r in rows])
    for field in ('config_to_auth_ms', 'hello_to_auth_ms'):
        out['delta_median_' + field] = round(median(out['after'][field]) - median(out['before'][field]), 3)
    return out


def session(name):
    path = ROOT / name
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    assert 'RAM validated with no CA / leaf file' in lines
    assert not any(l.startswith(('DECODE_ERROR', 'rejected')) or 'BearSSL error' in l for l in lines)
    ticks = {}
    for key, find in [('auth', 'TLS 1.2 authenticated'), ('complete', 'AUTH_COMPLETE sent'),
                      ('discovery', 'authenticated service discovery completed'),
                      ('present', 'projection frame presented'), ('yield', 'yielded to the stock display'),
                      ('resume', 'projection resumed on'), ('restart', 'restart picture accepted'),
                      ('cancel', 'USB read cancelled'), ('reply', 'authenticated GOODBYE reply')]:
        ticks[key] = [int(l.split()[1]) for l in lines if l.startswith('trace ') and find in l]
    assert ticks['auth'][0] <= ticks['complete'][0] <= ticks['discovery'][0] <= ticks['present'][0]
    touches = [int(l.split()[-1]) for l in lines if l.startswith('input-sent ')]
    assert touches == [2, 3] * sum(l.startswith('issued tap ') for l in lines)
    final, = [literal_eval(l[6:]) for l in lines if l.startswith('final ')]
    counts, = [literal_eval(l.split(' ', 1)[1]) for l in lines if l.startswith('guest_stopped ')]
    out = dict(log=digest(path), ticks=ticks, touch_pairs=len(touches)//2, video_push_calls=counts[0x65fc],
               pcm_attempts=counts[0x7fcc], dma_bytes=counts['dma', 1208434696],
               dma_bytes_in_blocks_containing_sound=counts['nz', 1208434696], final=final)
    if name == 'phone41c.log':
        assert len(ticks['yield']) == 2 and ticks['cancel'] and not final['goodbye']
        out['last_resume_to_cancel_s'] = (ticks['cancel'][0] - ticks['resume'][-1]) / 32768
        return out
    assert all(final.values()) and ticks['reply'] and not ticks['cancel']
    clear, = (int(l.split()[-1]) for l in lines if l.startswith('issued clear '))
    rx = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith('rxmeta ')]
    start = ticks['yield'][0]
    before_clear = [r for r in rx if start < r[0] < clear]
    assert all(r[1:] == (4, 0, 8202) for r in before_clear[:151])
    assert before_clear[151][1:] == (4, 32770, 2) and before_clear[-1][1:] == (3, 32770, 2)
    assert any(r[0] > clear and r[1:3] == (4, 32769) for r in rx)
    nz = [literal_eval(l[7:]).get(('nz', 1208434696), 0) for l in lines[:lines.index('issued clear '+str(clear))]
          if l.startswith('counts ')]
    assert max(nz) < out['dma_bytes_in_blocks_containing_sound']
    out.update(music_after_yield=151, music_pcm_bytes=151*8192, yield_to_audio_stop_s=(before_clear[151][0]-start)/32768,
               clear_to_restart_s=(ticks['restart'][0]-clear)/32768, nz_bytes_before_clear=max(nz))
    return out


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    print(json.dumps(dict(before=pe(WORKER, NEW), after=pe(SERVICE_WORKER, SERVICE),
                          arm=[cost(name) for name in ('chain4.log', 'chain5.log')],
                          guest_hz=32768, samsung=[session(name) for name in ('phone41c.log', 'phone41d.log')]),
                     indent=2))
