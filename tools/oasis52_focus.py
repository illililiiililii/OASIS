"""Separate video traffic in flight during rear preemption from post-release data.

Only the archived, selected OASIS 51 rows are inputs. All durations in the
left part of the output use the host clock. Rear markers use CE ticks.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/oasis51'
HZ = 32768


def windows(data):
    rows = data['events']
    if any(len(r) != 10 for r in rows) or any(
            b[i] < a[i] for a, b in zip(rows, rows[1:]) for i in (0, 1, 6, 7, 8, 9)):
        raise ValueError('invalid row or non-monotonic clock/counter')

    def event(lo, hi, direction, code, value=None, last=False):
        candidates = [r for r in rows if lo < r[1] < hi and r[2:5] == [direction, 3, code]
                      and (value is None or r[5] == value)]
        if not candidates:
            raise ValueError(f'missing video event {direction} {code} between {lo} and {hi}')
        return candidates[-1 if last else 0]

    lower = -1
    for (n, rear), (m, clear) in zip(data['rear'], data['clear'], strict=True):
        if n != m or not lower < rear < clear:
            raise ValueError('unpaired rear interval')
        native = event(rear, clear, 2, 0x8008, 2)
        ack = event(lower, rear, 2, 0x8004, last=True)
        # The selected log omits some frames. Use the row with the same counter.
        prior = event(lower, ack[1], 1, 0, last=True)
        stop = event(native[1], clear, 1, 0x8002)
        tail = event(native[1], stop[1], 1, 0)
        projected = event(clear, rows[-1][1] + 1, 2, 0x8008, 1)
        start = event(projected[1], rows[-1][1] + 1, 1, 0x8001)
        fresh = event(start[1], rows[-1][1] + 1, 1, 0)
        if not (prior[8] == ack[8] == native[8] == tail[8] - 1 and
                projected[8] == start[8] == fresh[8] - 1):
            raise ValueError('cannot identify adjacent DATA across these samples')
        yield (n, ack[8], ack[0] - prior[0], native[0] - ack[0],
               native[6] - ack[6], native[9] - ack[9], tail[0] - native[0],
               stop[8] - native[8], fresh[8], round((fresh[1] - clear) * 1000 / HZ, 1))
        lower = clear


if __name__ == '__main__':
    print('trial rear video data_ack_ms ack_native_ms host_video_delta ce_au_delta '
          'native_data_ms tail_count post_start_video clear_data_guest_ms')
    for trial in ('cadence', 'recover51'):
        for window in windows(json.loads((ROOT / (trial + '.json')).read_bytes())):
            print(trial, *window)
