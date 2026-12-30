"""Locate exact display work between accepted writes and their USB credits."""
import json
import sys
from check150_audit import ROW, ROOT, PREFIX, SIZES, inspect, passed


def ms(t):
    return round(t * 1000 / 32768, 3)


def overlap(n, variant):
    if variant not in ('Last', 'Bound', 'Wide', 'Slice', 'Front', 'Lead', 'Burst') or not __debug__:
        raise ValueError('strict mixed-size evidence required')
    result = inspect(n, variant)
    folder = ROOT / (PREFIX + variant + n)
    events = [(tick, op, ch, a, b) for _, tick, op, ch, a, b, _, _ in
              ROW.iter_unpack((folder/'stages64.bin').read_bytes())]
    writes = [t for t, op, ch, a, b in events if (op, ch, a, b) == (73, 4, 0, 3840)]
    credits = [t for t, op, ch, a, b in events if (op, ch, a, b) == (70, 6, 32772, 6)]
    assert len(writes) == 34 and len(credits) == 12 and result['refused'] == 0
    spans = [(t, op, a, b) for t, op, ch, a, b in events if ch == 3 and op in (128, 129)]
    assert len(spans) == 60
    paints = []
    for (t, op, fmt, arg), (u, end, mode, ok) in zip(spans[::2], spans[1::2], strict=True):
        assert (op, end, fmt, mode, arg, ok) == (128, 129, 2, 2, 0, 1)
        assert u >= t and (not paints or t >= paints[-1][1])
        paints.append((t, u))

    def cost(lo, hi):
        return sum(max(0, min(hi, b) - max(lo, a)) for a, b in paints)

    total = 0
    tails = []
    order = SIZES if variant in ('Front', 'Lead', 'Burst') else SIZES[::-1]
    for index, (size, ack) in enumerate(zip(order, credits, strict=True), 1):
        total += size
        blocks, remain = divmod(total, 640)
        if not remain:
            continue
        t = writes[blocks-1]
        assert t <= ack < writes[blocks]
        tails.append(dict(packet=index, bytes=remain, to_ack_ms=ms(ack-t), paint_ms=ms(cost(t, ack))))
    assert len(tails) == 8
    stalls = [dict(after=k, gap_ms=ms(b-a), paint_ms=ms(cost(a, b)))
              for k, (a, b) in enumerate(zip(writes, writes[1:]), 1) if (b-a)*1000 > 40*32768]
    return dict(physical=False, synthetic=True, variant=variant, trial=int(n),
                tails=tails, gaps_above_two_periods=stalls,
                blocked_tails=sum(t['paint_ms'] > 0 for t in tails),
                full_signal_gate=passed(result), max_zero_ms=result['samples']['post_dma']['internal_zero_ms'])


if __name__ == '__main__':
    print(json.dumps(overlap(*sys.argv[1:]), indent=2))
