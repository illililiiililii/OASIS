"""Rebuild an entirely empty, marker-free RC3 control DiskA for PC-only use."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from struct import pack_into

from pyfatfs.PyFatFS import PyFatFS
from build_gd13my_diska import PARTITION_OFFSET

# Bind the synthetic BPB, FAT32 layout and prefix to the earlier, partial-loss test.
SOURCE = '7e38c496f79a0335229d952414791fc501baef75a2f615173354d66fbb7da196'
SIZE = 269484032
SECTOR = 512
RESERVED = 32
FAT = 4065
CLUSTERS = 524288 - RESERVED - 2 * FAT


def create(source, target):
    with source.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != SOURCE:
            raise ValueError('Expected the renew27 followup missing.img control')
        stream.seek(0)
        data = bytearray(stream.read(PARTITION_OFFSET + SECTOR * RESERVED + 12))
    # Copy the pinned boot records, the two reserved entries and the root EOC only.
    for sector in (1, 7):
        pos = PARTITION_OFFSET + sector * SECTOR
        if data[pos:pos+4] != b'RRaA' or data[pos+484:pos+488] != b'rrAa':
            raise ValueError('Unexpected FSInfo')
        pack_into('<II', data, pos + 488, CLUSTERS - 1, 3)
    with target.open('xb') as out:
        out.write(data)
        out.seek(PARTITION_OFFSET + SECTOR * (RESERVED + FAT))
        out.write(data[-12:])
        out.truncate(SIZE)
    with target.open('rb') as stream:
        stream.seek(len(data) - 12)
        fat = data[-12:] + bytes(SECTOR * FAT - 12)
        if stream.read(len(fat)) != fat or stream.read(len(fat)) != fat:
            raise ValueError('FAT copies disagree or unexpected allocation')
        if any(stream.read(SECTOR)):
            raise ValueError('Root directory has surviving data')
    with PyFatFS(str(target), offset=PARTITION_OFFSET, read_only=True) as fs:
        if fs.listdir('/') or list(fs.walk.files()):
            raise ValueError('Expected an empty compact DiskA')
    with target.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('directory', type=Path, help='New disposable local workspace')
    args = parser.parse_args()
    args.directory.mkdir()
    print(create(args.source, args.directory / 'empty.img'))
