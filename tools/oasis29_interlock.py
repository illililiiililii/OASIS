"""OASIS .061 virtual DiskA admission and interlock. No device or repair API."""
from struct import Struct, unpack_from
from audit_gd13my_oem_app import verify_raw_chains
from verify_gd13my_oem_media import DISK_START_LBA, disk_partition_ranges

START = DISK_START_LBA + 2048
LIMIT = 393216  # Conservative budget. Real stock restore also uses higher clusters.
END = 512002     # Exclusive FAT index from the checked BPB.
FLOOR = 65536
WORDS = Struct('<128I')


def occupied(raw, k):
    used=0
    for j,word in enumerate(WORDS.unpack(raw)):
        index=k*128+j
        if index>=END:
            if word:
                raise ValueError('Nonzero FAT padding')
        elif index>=2:
            value=word & 0xfffffff
            if value==1 or END<=value<0xffffff8:
                raise ValueError('Out-of-range FAT target')
            used+=bool(value)
    return used


class Interlock:
    """Only whole commands on one virtual card. A refusal invalidates the trial."""
    def __init__(self, card):
        self.card = card
        self.failed = True
        self.pending = None
        self.count = 0
        if card.first_lba != DISK_START_LBA or card.overlay:
            raise ValueError('Unexpected card or late attachment')
        image = card.image
        pos = image.tell() if hasattr(image,'tell') else image.position
        try:
            image.seek(0)
            first,last = disk_partition_ranges(image.read(512))[0]['lba']
            if (first,last) != (START,START+524287):
                raise ValueError('Wrong DiskA geometry')
            image.seek(2048*512)
            data = bytearray(image.read(524288*512))
        finally:
            image.seek(pos)
        for lba,raw in card.initial_sectors.items():
            if START <= lba <= last:
                if len(raw)!=512:
                    raise ValueError('Invalid seed')
                i=(lba-START)*512
                data[i:i+512]=raw
        owned=verify_raw_chains(data,512000)
        fat=data[3072*512:7680*512]
        self.headers=[bytes(data[i*512:(i+1)*512]) for i in range(3072)]
        self.used=[occupied(fat[k*512:(k+1)*512],k) for k in range(4608)]
        if sum(self.used)!=owned:
            raise ValueError('Inconsistent physical cluster ownership')
        self.free=LIMIT-2-owned
        self.used=[self.used,self.used.copy()]
        self.balances=[self.free,self.free]
        self.minimum=self.free
        if self.free<FLOOR:
            raise ValueError('Initial reserve')
        self.failed=False

    def prepare(self, card, lba, raw):
        if self.failed or self.pending is not None or self.card is not card:
            raise ValueError('Invalid interlock state')
        self.failed=True
        self.count+=1
        start=lba-START
        end=start+len(raw)//512
        if not raw or len(raw)%512 or not 0<=start<end<=524288:
            raise ValueError('Command outside DiskA')
        changes={}
        balances=self.balances.copy()
        for sector in range(start,min(end,12288)):
            pos=(sector-start)*512
            block=raw[pos:pos+512]
            if sector<3072:
                if self.headers[sector]!=block:
                    raise ValueError('Reserved sector mutation')
                continue
            copy,k=divmod(sector-3072,4608)
            if k==0 and unpack_from('<II',block)!=(0xffffff8,0xfffffff):
                raise ValueError('Reserved FAT entry mutation')
            changes[copy,k]=occupied(block,k)
            balances[copy]+=self.used[copy][k]-changes[copy,k]
        free=min(balances)
        if free<FLOOR:
            raise ValueError(f'Reserve violation at command {self.count}, remaining {free}')
        self.pending=balances,changes

    def complete(self):
        if self.pending is None:
            raise ValueError('No prepared command')
        self.balances,changes=self.pending
        self.free=min(self.balances)
        for (copy,k),count in changes.items():
            self.used[copy][k]=count
        self.minimum=min(self.minimum,self.free)
        self.pending=None
        self.failed=False
