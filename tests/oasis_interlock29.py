"""Feed pinned captures through the pre-publication guard, never boot or write a card."""
from types import SimpleNamespace
import json
from oasis29_interlock import Interlock, START, DISK_START_LBA
from oasis29_provenance import RUN, STOCK, read_doc, LAB, PREPARED, PINS, records, file_hash
from verify_gd13my_oem_media import disk_partition_ranges, read_update_journal


def replay(case,folder,seeds,trace):
    with STOCK.open('rb') as image:
        parts=disk_partition_ranges(image.read(512))
        initial={}
        for path,pin in seeds:
            assert file_hash(path)==pin
            initial.update(read_update_journal(path,parts))
        card=SimpleNamespace(first_lba=DISK_START_LBA,image=image,overlay={},initial_sectors=initial)
        assert file_hash(folder/'oem.mmc')==trace
        guard=Interlock(card)
        assert image.tell()==512
        with (folder/'oem.mmc').open('rb') as f:
            for seq,lba,raw in records(f):
                try:
                    guard.prepare(card,lba,raw)
                except ValueError as e:
                    assert case=='27C' and str(e).startswith('Reserve violation') and seq<3902
                    assert guard.failed and guard.pending is None
                    return dict(case=case,blocked=seq,reason=str(e),minimum=guard.minimum)
                guard.complete()
        assert case=='PC26' and seq==6780
        return dict(case=case,completed=seq,minimum=guard.minimum)


if __name__=='__main__':
    if not __debug__ or file_hash(STOCK)!='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197':
        raise RuntimeError('Pinned stock required')
    print(json.dumps([replay('PC26',LAB,[PREPARED],read_doc('old')['trace']),
                      replay('27C',RUN/PINS[1][0],[(RUN/PINS[0][0]/'writes.bin',PINS[0][1])],
                             read_doc('full')['trace']['trace'])],indent=2))
