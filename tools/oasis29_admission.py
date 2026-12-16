"""OASIS PC-only DiskA checks around each phase of the .061 OEM experiment."""
from contextlib import ExitStack, contextmanager
from types import SimpleNamespace

from av11_bind import read_share
from oasis29_interlock import DISK_START_LBA, Interlock
from stage_gd13my_media import digest
from verify_gd13my_oem_media import disk_partition_ranges, read_update_journal

STOCK_SHA='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'


def check(stock, journals):
    """Call with Windows read shares held. No repair and no phase skip."""
    if digest(stock)!=STOCK_SHA:
        raise ValueError('Unexpected OEM DiskA')
    with stock.open('rb') as image:
        parts=disk_partition_ranges(image.read(512))
        sectors={}
        for path,pin in journals:
            if digest(path)!=pin:
                raise ValueError('Changed seed journal')
            sectors.update(read_update_journal(path,parts))
        card=SimpleNamespace(first_lba=DISK_START_LBA,image=image,overlay={},initial_sectors=sectors)
        return Interlock(card).free


@contextmanager
def hold(stock,media,journals):
    """Keep both backings and every input journal read-shared through guest exit."""
    with ExitStack() as locks:
        for path in (stock,media,*(path for path,_ in journals)):
            locks.enter_context(read_share(path))
        yield check(stock,journals)
