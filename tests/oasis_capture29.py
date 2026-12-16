"""OASIS check all observed sector prefixes. No guest, no medium writes."""
import json
import io
from oasis29_capture import Capture, SECTOR, KEY, SIZE, digest
from oasis_restart29 import PINNED
from oasis29_empty import STOCK, PIN, OFFSET, file_hash
from oasis29_provenance import records, read_doc, DISK_START_LBA, LAB, PREPARED, RUN, PINS, apply

STRIDE = KEY.size+SECTOR


def rejected(op, *args):
    try:
        op(*args)
    except ValueError:
        return
    raise AssertionError('unsafe release')


def exercise(original, side):
    if side:
        seed = RUN/PINS[0][0]/'writes.bin', PINS[0][1]
        path = RUN/PINS[1][0]/'oem.mmc'
        pin = read_doc('full')['trace']['trace']
    else:
        seed = PREPARED
        path = LAB/'oem.mmc'
        pin = read_doc('old')['trace']
    raw = path.read_bytes()
    assert digest(raw).hex()==pin
    assert file_hash(seed[0])==seed[1]
    disk = bytearray(original)
    apply(disk, seed[0])
    assert file_hash(seed[0])==seed[1]
    journal = Capture(original, PINNED)
    oracle = {}
    torn = []
    recut_needs_repair = 0
    total = 0
    repeats = 0
    inside = 0

    def stage(start, payload):
        nonlocal repeats
        ticket, packet = journal.prepare(start, payload)
        if packet:
            rejected(journal.release, ticket, packet[:-1])
            rejected(journal.release, ticket, bytes([packet[0]^1])+packet[1:])
        rejected(journal.release, object(), packet)
        pos, ready = journal.release(ticket, memoryview(packet).tobytes())
        assert ready==payload and pos==start
        rejected(journal.release, ticket, packet)
        # Independent reconstruction from the returned record bytes.
        for j in range(0,len(packet),STRIDE):
            i, = KEY.unpack_from(packet,j)
            assert i not in oracle and start<=i<start+len(payload)//SECTOR
            oracle[i]=packet[j+KEY.size:j+STRIDE]
        repeats += len(payload)//SECTOR-len(packet)//STRIDE
        return ready

    for j in range(0,SIZE,SECTOR):
        if original[j:j+SECTOR]!=disk[j:j+SECTOR]:
            stage(j//SECTOR,bytes(disk[j:j+SECTOR]))
            assert oracle[j//SECTOR]==original[j:j+SECTOR]
    seeded=len(oracle)
    for n,lba,block in records(io.BytesIO(raw)):
        start = lba-DISK_START_LBA-2048
        payload = stage(start,block)
        for j in range(0,len(payload),SECTOR):
            i = start+j//SECTOR
            pos = i*SECTOR
            target = payload[j:j+SECTOR]
            # Induction: unchanged sectors remain covered. Check the only
            # sector changed by this step against the *first* preimage.
            assert oracle[i]==original[pos:pos+SECTOR]
            if (side and n in (3902,3903)) or (not side and n==4629 and j==843*SECTOR):
                old = bytes(disk[pos:pos+SECTOR])
                assert old != target
                # Cut the forward write at every byte boundary. Interrupt
                # rollback again at the complementary byte and retry.
                for k in range(1,SECTOR):
                    mixed = target[:k]+old[k:]
                    retry = bytearray(oracle[i][:SECTOR-k]+mixed[SECTOR-k:])
                    if retry != oracle[i]:
                        recut_needs_repair += 1
                        retry[:] = oracle[i]
                    assert retry == original[pos:pos+SECTOR]
                torn.append([n,i])
            disk[pos:pos+SECTOR] = target
            total += 1
            inside += int(j+SECTOR<len(payload))
    checkpoint=journal.checkpoint()
    assert len(checkpoint)==len(oracle)*STRIDE
    held=digest(checkpoint)
    assert len(torn)==(2 if side else 1)
    if not side:
        assert held.hex()=='d72d1762a28b9450c4ac4b4e6b59d243fcddb0c9be9bac050d544e2f3d05de77'
    # Simulate loss of all live transaction state. Restore using only
    # finalized checkpoint bytes after verifying the complete hash.
    del journal, oracle
    assert digest(checkpoint)==held
    for j in range(0,len(checkpoint),STRIDE):
        i, = KEY.unpack_from(checkpoint,j)
        disk[i*SECTOR:(i+1)*SECTOR]=checkpoint[j+KEY.size:j+STRIDE]
    assert disk==original
    return dict(trace=pin,commands=n,seeded=seeded,sector_prefixes=total,inside=inside,
                rewrites=repeats,backup_bytes=len(checkpoint),pin=held.hex(),
                still_different_after_recut=recut_needs_repair, torn_sites=torn,byte_pairs=len(torn)*511,final=digest(disk).hex())


if __name__=='__main__':
    if not __debug__ or file_hash(STOCK)!=PIN:
        raise RuntimeError('Pinned PC snapshot required')
    with STOCK.open('rb') as f:
        f.seek(OFFSET)
        original=f.read()
    print(json.dumps([exercise(original,side) for side in (False,True)],indent=2))
