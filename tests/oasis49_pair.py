"""Replay the numerical assertions in PAIR.md, without a handset or guest."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/oasis49'


def load(name):
    record = json.loads((ROOT / (name + '.json')).read_bytes())
    assert record['profile'] == name.split('-')[0] and record['clock_hz'] == 44100
    events = record['first_sample_wall_s_guest_tick']
    assert {'discovery', 'frame', 'scalar', 'release'} <= events.keys()
    assert 'fault' not in events and 'memory_fallback' not in events
    assert record['discovery_frame_destroyed_listener'][3]
    return record


def music(name):
    session = load(name)
    rear, = session['rear']
    before = rear['at_request']
    end = session['totals']
    assert 3 * 32768 <= rear['clear_tick'] - rear['rear_tick']
    assert before['music_data'] == before['music_ack_sent'] >= 405
    assert before['music_bytes'] == 8192 * before['music_data']
    assert before['video_ack_sent'] == before['video_codec'] + before['video_data']
    assert before['wave_nonzero'] and any(k.startswith('dma_nonzero_block_bytes_') and v
                                          for k, v in before.items())
    assert not any(end.get(k) for k in ('music_ack_failed','video_ack_failed','pcm_error'))
    window = session['active_window']
    lo, hi = (session['samples'][window[k]] for k in ('from_sample','to_sample'))
    assert lo[1] < hi[1] < rear['rear_tick']
    assert hi[1]-lo[1] == window['guest_ticks']
    assert hi[0]-lo[0] == window['host_seconds']
    assert hi[2]-lo[2] == window['video_data'] == window['video_ack_sent'] == 0
    packets = hi[3]-lo[3]
    first_ack, last_ack = window['music_ack_at_samples']
    assert packets == window['music_data'] and first_ack == lo[3]
    assert last_ack - first_ack == window['music_ack_sent']
    # Dispatch precedes the return from the music credit call. The final
    # periodic pc4-auto sample had one open credit, closed by takeover.
    assert hi[3] - last_ack == (1 if name == 'pc4-auto' else 0)
    assert before['music_ack_sent']-last_ack == before['music_data']-hi[3]+(hi[3]-last_ack)
    assert window['music_bytes'] == packets * 8192 and window['read_failed'] == 0
    assert end['pcm_queued'] == before['pcm_queued']
    assert end['music_ack_sent'] == before['music_ack_sent']
    interval, = session['loss_intervals']
    assert interval['end'] == 'open' and interval['music_packets'] > 0
    assert not end.get('music_stop') and 'goodbye' not in session['first_sample_wall_s_guest_tick']
    if name == 'pc4-auto':
        assert 'resume_timeout' in session['first_sample_wall_s_guest_tick']
        assert end['video_start'] == 1 and not end.get('video_stop')
    if name != 'pc4-music':
        assert end['video_data'] == before['video_data']
        assert 'read_cancel' in session['first_sample_wall_s_guest_tick']
    guest_s = window['guest_ticks'] / 32768
    pcm_s = window['music_bytes'] / (48000 * 2 * 2)
    print(name, f'{guest_s:.3f} guest s, {pcm_s:.3f} PCM s, {packets/guest_s:.3f} packets/guest s, '
          f'{window["reads"]/packets:.3f} reads/packet, {end["peak_8192_run"]} consecutive')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    quiet = load('pc4-clocked')
    assert quiet['active_window'] is None and not quiet['totals'].get('music_data')
    assert len(quiet['rear']) == 5
    for i, cycle in enumerate(quiet['rear'], 1):
        changed = cycle['post_clear_first_increase']
        assert changed['video_stop'][1] == i and changed['video_codec'][1] == i+1
        assert changed['video_data'][1] > cycle['at_request']['video_data']
    for name in ('pc4-music', 'trial2-music', 'pc4-auto'):
        music(name)
