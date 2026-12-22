"""Read-only capacity model and ARM GCF/zlib checks. No images or assets written."""
import argparse
from collections import Counter
from statistics import median
from time import perf_counter_ns
from hashlib import sha256
import json
from struct import pack, unpack_from
import zlib

from unicorn import UC_HOOK_CODE, UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_R6, UC_ARM_REG_R11, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR
from oasis53_arm import Arm, TMP, REG, DOC, OFFICIAL, load, OEM, app_files
from oasis27_delta import resources
from oasis30_cycle import lab

WORK = lab.WORK
ROOT = WORK / 'astra42/A009-PC-ONLY-HOLD'
RB = '/application/av/rbmedia_lit.gcf'
NAV = '/application/navi/nfdnavigui_lit.gcf'
BT = '/application/bt/dhabiggui_lit.gcf'
BLOCK = 32768


def read(path):
    return json.loads(path.read_bytes())


def fat2():
    with lab.MEDIA.open('rb') as disk:
        start, size = unpack_from('<II', disk.read(512), 470)
        disk.seek(start * 512)
        boot = disk.read(512)
        bps, spc, res, fats = unpack_from('<HBHB', boot, 11)
        sectors, per = unpack_from('<II', boot, 32)
        assert bps == 512 and sectors == size and fats == 2 and boot[82:90] == b'FAT32   '
        disk.seek((start + res) * bps)
        fat = disk.read(per * bps)
        assert fat == disk.read(per * bps)
        clusters = (sectors - res - fats * per) // spc
        free = sum(unpack_from('<I', fat, i * 4)[0] & 0x0fffffff == 0 for i in range(2, clusters + 2))
        return dict(source='media-v2 map partition only', capacity=clusters * spc * bps,
                    free=free * spc * bps, cluster=spc * bps)


def capacities():
    out = {'DiskA2': fat2()}
    for what, folder, proof in (
            ('install', WORK/'astra42/cycle-A009/install-applied', read(DOC.parent/'oasis42/audit.json')['install']['applied']),
            ('return45', WORK/'astra46/return1/restore-applied', read(DOC.parent/'oasis46/restore.json')['phases']['applied'])):
        assert sha256((folder/'report.json').read_bytes()).hexdigest() == proof['report']
        cap = read(folder/'capacity.json')
        row = {}
        for part in ('0', '2'):
            c = cap[part]
            n = c['data_capacity_bytes']
            start, peak, end = [max(c[k + '_used_bytes']) for k in ('initial', 'peak', 'final')]
            assert n - peak == proof['minimum_free'][part] and c['cluster_bytes'] == 512
            row[part] = dict(capacity=n, start=start, peak=peak, end=end, free_end=n-end,
                             temporary_over_larger_endpoint=peak-max(start, end), free_min=n-peak)
        observations = [json.loads(line) for line in (folder/'root-store.jsonl').read_bytes().splitlines()]
        row['root_samples'] = len(observations)
        row['root_min_free'] = min(x['root_store_free_bytes'] for x in observations)
        row['root_max_used'] = max(x['root_store_used_bytes'] for x in observations)
        out[what] = row
    return out


def make_pack(entries):
    # RAM-only PC test format. Group consecutive blocks by file and GCF offset.
    count = sum((len(x)+BLOCK-1)//BLOCK for _, _, x in entries)
    index = bytearray(pack('<4I', 53, count, 20, BLOCK))
    body = bytearray()
    for file_id, off, raw in entries:
        for start in range(0, len(raw), BLOCK):
            chunk = raw[start:start+BLOCK]
            blob = zlib.compress(chunk, 6)
            index.extend(pack('<5I', file_id, off, len(blob), len(chunk), zlib.crc32(chunk)))
            body.extend(blob)
    return bytes(index + body)


def unpack_arm(files, image, entries, timing):
    # Call the original CE uncompress export. Intercept malloc/free/memcpy/memset only.
    a = Arm(files, '/shared/zlibce600.dll')
    u = a.u
    src, dst, heap = TMP + 16, TMP + 0x10000, TMP + 0x20000
    live = {}
    high = total = calls = block_bytes = 0
    def malloc(size, *_):
        nonlocal high
        pos = max([heap] + [k + v for k, v in live.items()])
        ptr = (pos + 15) & ~15
        assert size and ptr + size <= TMP + 0x3c000
        live[ptr] = size
        high = max(high, ptr + size - heap)
        return ptr
    def release(ptr, *_):
        if ptr:
            del live[ptr]
        return 0
    def copy(d, s, n, _):
        assert n <= BLOCK
        u.mem_write(d, bytes(u.mem_read(s, n)))
        return d
    def fill(d, c, n, _):
        assert n <= 65536
        u.mem_write(d, bytes([c & 255]) * n)
        return d
    def basic(cpu, pc, size, _):
        nonlocal block_bytes
        block_bytes += size
    timings = []
    if not timing:
        u.hook_add(UC_HOOK_BLOCK, basic)
    for ordinal, f in [(1041, malloc), (1018, release), (1044, copy), (1047, fill)]:
        a.handlers[f'coredll.dll#{ordinal}'] = f
    magic, count, stride, limit = unpack_from('<4I', image)
    assert (magic, stride, limit) == (53, 20, BLOCK)
    cursor = 16 + count*stride
    decoded = {}
    parts = []
    ref = {(fid, off): raw for fid, off, raw in entries}
    for i in range(count):
        fid, off, size, length, crc = unpack_from('<5I', image, 16 + i*stride)
        key = (fid, off)
        data = decoded.setdefault(key, bytearray())
        raw = ref[key][len(data):len(data)+length]
        blob = image[cursor:cursor+size]
        assert len(blob) == size and length == len(raw)
        parts.append((blob, raw))
        cursor += size
        assert 0 < len(blob) <= 33000 and len(raw) <= BLOCK
        u.mem_write(src, blob)
        u.mem_write(dst - 1, b'!' * (len(raw) + 2))
        a.put(TMP, len(raw))
        t0 = perf_counter_ns()
        rc = a.run('uncompress', dst, TMP, src, len(blob))
        timings.append((perf_counter_ns() - t0) / 1e6)
        assert rc == 0 and not live and a.get(TMP) == len(raw)
        assert bytes(u.mem_read(dst-1, len(raw)+2)) == b'!' + raw + b'!'
        data.extend(u.mem_read(dst, length))
        assert zlib.crc32(data[-length:]) == crc
        calls += 1
        total += len(raw)
    assert cursor == len(image) and decoded == ref
    # The first blob must fail with a damaged checksum even if pixels arrived.
    blob, raw = parts[0]
    u.mem_write(src, blob[:-1] + bytes([blob[-1] ^ 1]))
    a.put(TMP, len(raw))
    prior = block_bytes
    rc = a.run('uncompress', dst, TMP, src, len(blob))
    assert rc != 0 and not live
    fallback = ref[entries[0][:2]] if rc else bytes(u.mem_read(dst, len(raw)))
    assert fallback == entries[0][2]
    cost = dict(unicorn_block_bytes=prior)
    if timing:
        cost = dict(pc_total_ms=sum(timings), pc_median_ms=median(timings), pc_max_ms=max(timings))
    return decoded, dict(blocks=calls, output=total, heap_high=high, checksum_error=rc,
                calls_including_fault=a.calls, **cost)


def nav_arm(files, records, data_start):
    # Reuse the offsets and CE boundaries established by tests/oasis_gcf27_arm.py.
    a = Arm(files, '/application/navi/gddnavi.exe')
    u = a.u
    handle, obj, frame, buf = 0x1234, TMP, TMP + 0x2000, TMP + 0x4000
    a.put(obj+8, handle)
    a.put(obj+0x30, data_start)
    cursor = length = 0
    calls = Counter()
    fail = False
    def intercept(cpu, pc, size, _):
        nonlocal cursor, length
        x, y, n, mode = [cpu.reg_read(r) for r in REG]
        if pc == 0x2cf264:
            assert x == handle and mode in (0, 1) and not n
            cursor = (cursor if mode else 0) + y
            ret = cursor
            calls['seek'] += 1
        elif pc == 0x2842a8:
            assert x == handle and 0 < n <= BLOCK
            assert (frame-80 <= y and y+n <= frame) or (y == buf and n == length)
            if fail:
                ret = 0
            else:
                data = current[cursor-off:cursor-off+n]
                assert len(data) == n
                cpu.mem_write(y, data)
                a.put(mode, n)
                cursor += n
                ret = 1
            calls['read'] += 1
        else:
            assert x <= BLOCK
            length = x
            ret = buf
            calls['alloc'] += 1
        cpu.reg_write(REG[0], ret)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
    for pc in (0x2cf264, 0x2842a8, 0x2844f4):
        u.hook_add(UC_HOOK_CODE, intercept, begin=pc, end=pc)
    for fail, (off, raw) in [(False, rec) for rec in records] + [(True, records[0])]:
        current = bytes(raw)
        u.reg_write(UC_ARM_REG_SP, frame-256)
        u.reg_write(UC_ARM_REG_R11, frame)
        u.reg_write(UC_ARM_REG_R6, obj)
        u.reg_write(REG[1], off-data_start)
        length = 0
        end = 0x298348 if fail else 0x298200
        u.emu_start(0x2980d8, end, count=500)
        assert u.reg_read(UC_ARM_REG_PC) == end
        if not fail:
            assert length == len(raw)-11 and u.mem_read(buf, length) == raw[11:]
        else:
            assert length == 0
    return dict(read_ok=len(records), injected_read_error=1, boundaries=calls)


def main():
    if not __debug__:
        raise RuntimeError('requires assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', action='store_true', help='time PC calls without block tracing')
    args = parser.parse_args()
    off = load(OEM/'GD13MY')
    pair = load(ROOT/'archive')
    pins = read(DOC.parent/'oasis42/candidate.json')
    assert tuple(sha256(x).hexdigest() for x in off) == OFFICIAL
    assert [sha256(x).hexdigest() for x in pair] == [pins['archive'][p] for p in ('APP.hdr', 'APP.spd.000')]
    stock = {p.lower(): b for p,b in app_files(*off)}
    files = {p.lower(): b for p,b in app_files(*pair)}
    assert RB not in files
    files[RB] = stock[RB]
    assert len(files) == 123 and {n:sha256(v).hexdigest() for n,v in files.items()} == read(ROOT/'installed.json')
    result = {'usage': capacities()}
    # PC components as a space envelope only. Do not merge or write them.
    components = {}
    for rel, pin in [
            ('astra51/probe-audio50-recover51-dev49-worker/i30usb.dll',
             'cc23a6c0f20b8ce33af8addb2697a9e574e0c3a173c1dfbb3125c0d2d40970c2'),
            ('astra50/prepared/i30lc50.dll',
             'a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'),
            ('accel9-ce/probe3/i30sf9.dll',
             '7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0')]:
        component = WORK/rel
        payload = component.read_bytes()
        assert sha256(payload).hexdigest() == pin and len(payload)%512 == 0
        components[component.name] = len(payload)
    base_driver = len(files['/application/navi/i30usb.dll'])
    result['pc_components'] = dict(files=components, replaced_driver=base_driver,
                                   hypothetical_delta=sum(components.values())-base_driver)
    for name, group in [('factory', stock), ('A009', files)]:
        result[name] = dict(bytes=sum(map(len, group.values())),
                            allocated=sum((len(v)+511)//512*512 for v in group.values()))
    blocks, report, entries = [], {}, []
    for name in (RB, NAV, BT):
        data = files[name]
        head, rec = resources(data)
        seen, unique = set(), []
        for off, raw in rec:
            if raw not in seen:
                unique.append((off, raw))
                seen.add(raw)
        assert all(x[:3] == b'RC\x01' and x[11:13] == b'BM' for _,x in rec)
        report[name] = dict(bytes=len(data), delta=len(data)-len(stock[name]), header=head,
                            entries=len(rec), exact_duplicate_bytes=len(data)-head-sum(len(x) for x in seen),
                            duplicates=len(rec)-len(seen), formats=Counter(str(unpack_from('<HI',x,39)) for x in seen))
        # Sample each file at four size bands. Compress each resource independently.
        sample = []
        for lo, hi in [(1024,4096), (4096,16384), (16384,BLOCK), (65536,1048576)]:
            group = [(p,x) for p,x in unique if lo <= len(x) < hi]
            if group:
                sample.append(group[len(group)//2])
        if name == NAV:
            nav_start = head
        for p, raw in sample:
            entries.append(((RB, NAV, BT).index(name), p, raw))
            chunks = [(zlib.compress(raw[i:i+BLOCK], 6), raw[i:i+BLOCK]) for i in range(0,len(raw),BLOCK)]
            blocks.extend(chunks)
            report[name].setdefault('samples', []).append([p,len(raw),sum(len(c) for c,_ in chunks)])
    result['resources'] = report
    image = make_pack(entries)
    decoded, result['zlib'] = unpack_arm(files, image, entries, args.timing)
    selected = [(p, data) for (fid,p), data in decoded.items() if fid == 1 and len(data)<BLOCK]
    result['nav_reader'] = nav_arm(files, selected, nav_start)
    result['pack'] = dict(bytes=len(image), header_bytes=16+20*len(blocks),
                          raw=sum(len(x) for _,x in blocks), largest_input=max(len(c) for c,_ in blocks))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
