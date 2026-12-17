"""Read-only 27C provenance and self-consistent duplicate checkpoint test.

All damage, backup and recovery operations are private memory. This is not an
MMC write, device durability test or independent recovery implementation.
"""
import gc
import json
from struct import unpack_from

from oasis29_empty import OFFSET, PIN, STOCK, file_hash
from oasis29_provenance import CASES, DOC, PINS, RUN, apply, read_doc
from oasis29_shadow import SECTOR, SIZE, digest, plan, simulate

ORIGINAL = 'f9adfafa29ceb4b35027e522b1919ffcaba3ddf75942b374096f6b440464b022'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    require(file_hash(STOCK) == PIN, 'stock image hash mismatch')
    with STOCK.open('rb') as source:
        source.seek(OFFSET)
        original = source.read(SIZE)
    require(len(original) == SIZE and digest(original).hex() == ORIGINAL, 'stock volume mismatch')
    seeds = [(RUN / name / 'writes.bin', pin) for name, pin in PINS]
    cut = (RUN / CASES[1][0] / 'cut-8.bin', read_doc('recut')['cut'])
    fixtures = {row['case']: row for row in json.loads((DOC.parent / 'oasis29/restart.json').read_bytes())}
    results = []
    for name, chain in (('full27C', seeds[:2]), ('recut8', seeds + [cut])):
        state = bytearray(original)
        for path, pin in chain:
            require(file_hash(path) == pin, 'input trace hash mismatch')
            apply(state, path)
            require(file_hash(path) == pin, 'input trace changed')
        current = bytes(state)
        del state
        source_sha = digest(current)
        require(source_sha.hex() == fixtures[name]['before'], 'fault snapshot mismatch')
        fat = [unpack_from('<I', current, sector * SECTOR)[0] for sector in (3072, 7680)]
        require(fat == [0x334d4, 0x334d4], 'expected FAT copies not observed')
        backup = plan(original, current, original_sha=bytes.fromhex(ORIGINAL), source_sha=source_sha)
        size = 4 + SECTOR
        require(len(backup) >= 2 * size and len(backup) % size == 0, 'checkpoint too short')
        # Insert a duplicate near the end and recompute the checkpoint digest.
        # A trusted external digest cannot normally be changed by the attacker;
        # this deliberately isolates structural validation from hash checking.
        malformed = backup[:-size] + backup[-2*size:-size] + backup[-size:]
        malformed_sha = digest(malformed)
        try:
            simulate(current, malformed, source_sha=source_sha, backup_sha=malformed_sha,
                     original_sha=bytes.fromhex(ORIGINAL), stop_after=0)
        except ValueError as error:
            require(str(error) == 'Unexpected checkpoint address', 'wrong rejection path')
        else:
            raise ValueError('duplicate checkpoint accepted')
        require(digest(current) == source_sha and digest(original).hex() == ORIGINAL,
                'immutable inputs changed')
        results.append({'case': name, 'source_sha256': source_sha.hex(),
                        'fat_first_entries': [hex(v) for v in fat],
                        'clean_checkpoint_records': len(backup) // size,
                        'clean_checkpoint_sha256': digest(backup).hex(),
                        'duplicate_checkpoint_sha256': malformed_sha.hex(),
                        'duplicate_position_from_end': 2,
                        'requested_stop_before_first_write': True,
                        'result': 'rejected before scratch replay', 'inputs': [str(p) for p, _ in chain]})
        del current, backup, malformed
        gc.collect()
    require(file_hash(STOCK) == PIN, 'stock image changed')
    print(json.dumps({'scope': 'offline memory-only; no device writes or persistence claim',
                      'stock_image': str(STOCK), 'stock_image_sha256': PIN,
                      'stock_volume_sha256': ORIGINAL, 'results': results}, indent=2))


if __name__ == '__main__':
    main()
