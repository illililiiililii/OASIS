"""Offline negative test. Never map a hardware buffer or change the PC token ABI."""
from hashlib import sha256
import json
from oasis88_package import DOC, lab
from oasis76_bridge import SIZE, DSP, OUTPUT, exercise
from oasis77_bridge import owned_prefix
from check89_traffic import summarize

PAGE = 4096
LINE = 128
WORD_LIMIT = 65535


def up(n, step):
    return (n + step - 1) // step * step


def ranges(base, count):
    """Conservative externally shared ownership granule; never round into a peer."""
    if (base < 0 or count <= 0 or base + count > 2**32
            or (base | count) & (LINE - 1)):
        raise ValueError('not an exclusive cache span')
    chunk = WORD_LIMIT * 4 // LINE * LINE
    return [(p, min(chunk, base + count - p)) for p in range(base, base + count, chunk)]


def stale_peer(a, b, line):
    """Two dirty private line snapshots: can writeback B undo the commit to A?"""
    if a % 32 or b <= a or b % 32 or line not in (32, 64, 128):
        raise ValueError('invalid layout')
    size = (b // line - a // line + 1) * line
    if size > PAGE:
        raise ValueError('bounded experiment only')
    ram = bytearray(size)
    start = a // line * line
    x, y = a - start, b - start
    left, right = ram[:], ram[:]
    left[x:x+32] = bytes([1])*32
    right[y:y+32] = bytes([2])*32
    for offset,dirty in ((x,left),(y,right)):
        p = offset // line * line
        ram[p:p+line] = dirty[p:p+line]
    return ram[x:x+32] != left[x:x+32]


def verify(raw):
    summarize(raw)
    records = json.loads(raw)['records']
    for row in records:
        assert row['fenced'] and row['token_pa'] == row['output_pa'] + SIZE + 32*((row['seq']-1) % 2)
    assert {t['token_pa']-t['output_pa'] for t in records} == {SIZE,SIZE+32}
    assert all(t['output_pa'] % PAGE == 0 for t in records)
    rounded = up(SIZE, PAGE)
    result = []
    for size in (SIZE, rounded):
        ok, _, leaf, counters, root = exercise(size, 16)
        mapped = owned_prefix((bytes(16384), bytes(16384), (0,0)),
                              (root, leaf, tuple(counters)), DSP, OUTPUT, size)
        assert (ok, mapped) == ((0, 187*PAGE) if size == SIZE else (1, rounded))
        result.append(dict(request_B=size, returned=ok, mapped_B=mapped,
                           token_inside_translation=mapped >= SIZE+64))
    candidates = []
    for placement, offset, stride in (('PC', SIZE, 32), ('line_only', SIZE, LINE),
                                      ('separate_page', rounded, LINE)):
        a = OUTPUT + offset
        b = a + stride
        lost = [n for n in (32,64,128) if stale_peer(a,b,n)]
        assert lost == ([64,128] if placement == 'PC' else [])
        candidates.append(dict(placement=placement, hypothetical_lost_on_B_writeback=lost,
                               inside_rounded_frame_PTE=b+32<=OUTPUT+rounded,
                               inside_stock_section_pool=b+32<=0x83c00000))
    assert [c['inside_rounded_frame_PTE'] for c in candidates] == [True, True, False]
    assert all(c['inside_stock_section_pool'] for c in candidates)
    chunks = ranges(OUTPUT, SIZE)
    for base, n in ((1,SIZE),(0,SIZE+1),(0,0),(-LINE,LINE),(2**32-LINE,2*LINE)):
        try: ranges(base,n)
        except ValueError: continue
        raise AssertionError('unsafe maintenance span accepted')
    assert [n for _,n in chunks] == [262016,262016,243968]
    assert sum(n for _,n in chunks) == SIZE
    assert all(n//4 <= WORD_LIMIT for _,n in chunks)
    return dict(trace_sha256=sha256(raw).hexdigest(),frames=len(records),
                isolated_ARM_mapping=result,layouts=candidates,L1D_span_lengths_B=[n for _,n in chunks],
                scope='PTEs from stock code against synthetic tables. Hypothetical concurrent writers only. No cache or TLB device access.')


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    proof=verify((lab.WORK/'astra89/transfer89.out').read_bytes())
    dest=DOC/'oasis89/lease.json'
    blob=(json.dumps(proof,indent=2)+'\n').encode()
    if dest.exists():
        assert dest.read_bytes()==blob
    else:
        with dest.open('xb') as f: f.write(blob)
    print(proof['frames'], proof['L1D_span_lengths_B'])
