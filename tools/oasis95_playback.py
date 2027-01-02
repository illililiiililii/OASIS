"""Compare one Samsung meter capture with one projected LCD timeline, in host seconds.

The meter integrates levels over approximately one second. A positive player
sample is not proof of output. Do not count adjacent output, or a gap between
surveys, as a live music interval. No phone or device access is required.
"""
from bisect import bisect_left
from math import isfinite


def playback_windows(rows, lcd, route):
    """Return numeric aggregates only. LCD changes are neither FPS nor audio."""
    if route not in ('bt', 'usb'):
        raise ValueError('unknown music route')
    lcd = tuple(lcd)
    if not all(isfinite(t) for t in lcd) or any(a > b for a, b in zip(lcd, lcd[1:])):
        raise ValueError('out of order LCD')
    windows = []
    inactive_output = 0
    last = None
    current = None
    for row in rows:
        start, end = row['begin'], row['end']
        media = row['android']['players']['media']
        if (not isfinite(start) or not isfinite(end) or end <= start or
                (last is not None and start < last) or type(media) is not int or media < 0):
            raise ValueError('invalid or overlapping phone sample')
        if route == 'bt':
            if (type(row['concurrent']) is not bool or
                    type(row['levels']['bt_out']) is not int or row['levels']['bt_out'] < 0):
                raise ValueError('missing BT correlation')
            signal = row['concurrent'] and row['levels']['bt_out'] > 0
        else:
            if type(row['levels']['ce_out']) is not int or row['levels']['ce_out'] < 0:
                raise ValueError('invalid CE output count')
            signal = row['levels']['ce_out'] > 0
        if not media:
            inactive_output += int(signal)
            current = None
        else:
            # Never infer continuity through a missing one-second meter row.
            if current is None or start - last > 0.25:
                current = []
                windows.append(current)
            current.append((start, end, signal))
        last = end

    def summarize(group):
        begin, end = group[0][0], group[-1][1]
        edges = [begin]
        output = simultaneous = 0
        for start, stop, signal in group:
            # Count only changes inside a sampled half-open interval.
            i, j = bisect_left(lcd, start), bisect_left(lcd, stop)
            edges.extend(lcd[i:j])
            if signal:
                output += 1
                simultaneous += int(j > i)
        edges.append(end)
        return dict(samples=len(group), span_s=round(end-begin, 3),
                    output_samples=output, output_with_lcd_samples=simultaneous,
                    lcd_changes=len(edges)-2,
                    longest_without_observed_change_s=round(max(b-a for a, b in zip(edges, edges[1:])), 3))

    return dict(route=route, windows=[summarize(group) for group in windows],
                inactive_ce_output_samples=inactive_output if route == 'usb' else None)
