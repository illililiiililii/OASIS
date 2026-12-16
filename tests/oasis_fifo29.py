"""OASIS replay of virtual controller commands. Never a live installation."""
from contextlib import contextmanager
import json
from tempfile import TemporaryFile
from gd13my_mmio import ReadOnlyHsMmc
from oasis27_trace import capture
from oasis29_interlock import START, DISK_START_LBA
from oasis29_provenance import RUN, STOCK, read_doc, LAB, PREPARED, PINS, records, file_hash
from verify_gd13my_oem_media import disk_partition_ranges, read_update_journal, AppPartitionOverlay
from oasis26_oem import MEDIA
from hashlib import sha256


@contextmanager
def attached(seed, *, checkpoint=None):
    path,pin=seed
    assert file_hash(path)==pin
    original=ReadOnlyHsMmc.write_data
    with STOCK.open('rb') as app, MEDIA.open('rb') as media, TemporaryFile() as output:
        image=AppPartitionOverlay(media,app)
        card=ReadOnlyHsMmc(image,first_lba=DISK_START_LBA,writable_lbas=(START,START+524288))
        card.initial_sectors.update(read_update_journal(path,disk_partition_ranges(image.read(512))))
        card.state=4
        try:
            capture(output, checkpoint=checkpoint)
            yield card,output
        finally:
            ReadOnlyHsMmc.write_data=original


def submit(card,lba,raw,split):
    n=len(raw)//512
    card.write(0x130,4,0xffffffff)
    card.write(0x104,4,512|(n<<16))
    card.write(0x108,4,lba)
    card.write(0x10c,4,((25 if n>1 else 24)<<24)|(1<<21))
    assert card.write_lba==lba
    card.write_data(raw[:split])
    assert card.write_lba==lba and not card.read(0x130,4)&card.TC
    card.write_data(raw[split:])
    assert card.write_lba is None and card.read(0x130,4)&card.TC


def replay(case,folder,seed,trace):
    assert file_hash(folder/'oem.mmc')==trace
    with attached(seed) as (card,output),(folder/'oem.mmc').open('rb') as f:
        for seq,lba,raw in records(f):
            old={k:card.overlay.get(k) for k in range(lba,lba+len(raw)//512)}
            try:
                submit(card,lba,raw,len(raw)-4)
            except ValueError as e:
                assert case=='27C' and str(e).startswith('Reserve violation') and seq==2719
                assert all(card.overlay.get(k)==v for k,v in old.items())
                assert not card.read(0x130,4)&card.TC
                assert card.write_outcomes['completed']==seq-1
                return dict(case=case,blocked=seq,reason=str(e),completed=seq-1)
        assert case=='PC26' and seq==6780
        output.seek(0)
        h=sha256()
        for part in iter(lambda:output.read(1024*1024),b''):
            h.update(part)
        assert h.hexdigest()==trace
        return dict(case=case,completed=seq,trace=h.hexdigest())


def control(sector):
    with attached(PREPARED) as (card,output):
        # Include the reserved entry in the very last FIFO write of CMD25.
        lba=START+sector-1
        card.image.seek((lba-DISK_START_LBA)*512)
        data=bytearray(card.image.read(1024))
        data[512:516]=(210132).to_bytes(4,'little')
        try:
            submit(card,lba,data,512)
        except ValueError as exc:
            assert 'Reserved FAT entry' in str(exc)
            assert not card.overlay and output.tell()==0 and not card.read(0x130,4)&card.TC
            return str(exc)
        raise AssertionError('Publication escaped guard')


if __name__=='__main__':
    if not __debug__ or file_hash(STOCK)!='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197':
        raise RuntimeError('Pinned stock required')
    print(json.dumps([replay('PC26',LAB,PREPARED,read_doc('old')['trace']),
                      replay('27C',RUN/PINS[1][0],(RUN/PINS[0][0]/'writes.bin',PINS[0][1]),
                             read_doc('full')['trace']['trace']),
                      control(3072),control(7680)],indent=2))
