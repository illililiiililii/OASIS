"""Replay only whole completed virtual MMC commands, retaining their original order."""
from collections import Counter
from struct import unpack_from
from oasis27_trace import HEADER
from oasis27_cut import PREPARED
from oasis26_oem import RUN, STOCK, DISK_START_LBA, file_hash, disk_partition_ranges, read_update_journal
from verify_gd13my_oem_media import save_volatile_journal
import json

LAB=RUN/'ordered27'


def records(stream):
    seq=0
    while head:=stream.read(HEADER.size):
        if len(head)!=HEADER.size:
            raise ValueError('Short trace header')
        n,lba,count=HEADER.unpack(head)
        if n!=seq+1 or not 1<=count<=65536:
            raise ValueError('Sequence or length')
        block=stream.read(count*512)
        if len(block)!=count*512:
            raise ValueError('Partial command')
        yield n,lba,block
        seq=n


def analyze(folder, seeds, *, emit=None, full88=False):
    assert __debug__
    assert file_hash(STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    if full88:
        from oasis88_package import HOME
        if (emit is not None or folder.resolve().parent.parent!=HOME or
                folder.parent.name not in ("enhanced88a","return88enhanced1")):
            raise ValueError("only isolated PC full-payload trace review")
    rb_writes=0
    with STOCK.open('rb') as f:
        parts=disk_partition_ranges(f.read(512))
        start,end=parts[0]['lba']
        assert start==DISK_START_LBA+2048 and end-start==524287
        f.seek(2048*512)
        bpb=f.read(512)
        reserved=unpack_from('<H',bpb,14)[0]
        size=unpack_from('<I',bpb,36)[0]
        assert bpb[16]==2 and unpack_from('<H',bpb,11)[0]==512 and (reserved,size)==(3072,4608)
        f.seek((reserved+2048)*512)
        fat=[f.read(512) for _ in range(size*2)]
    begin=start+reserved
    for path,pin in seeds:
        assert file_hash(path)==pin
        for lba,data in read_update_journal(path,parts).items():
            if begin<=lba<begin+2*size:
                fat[lba-begin]=data
    diff={i for i in range(size) if fat[i]!=fat[i+size]}
    initial=len(diff)
    history=Counter()
    overlay={}
    windows=[]
    chosen=None
    first_equal=None
    last_bad=None
    total=0
    maximum=0
    with (folder/'oem.mmc').open('rb') as stream:
        for n,lba,block in records(stream):
            count=len(block)//512
            if lba<start or lba+count-1>end:
                raise ValueError('Outside DiskA')
            for i in range(count):
                sector=lba+i
                if 160216<=sector<160216+152767:
                    if not full88:
                        raise ValueError('Retained RB write')
                    rb_writes+=1
                piece=block[512*i:512*i+512]
                overlay[sector]=piece
                k=sector-begin
                if 0<=k<2*size:
                    fat[k]=piece
                    k%=size
                    if fat[k]!=fat[k+size]:
                        diff.add(k)
                    else:
                        diff.discard(k)
            total+=count
            history[bool(diff)]+=1
            maximum=max(maximum,len(diff))
            if diff:
                if last_bad!=n-1:
                    windows.append([n,n])
                last_bad=n
                windows[-1][1]=n
            elif first_equal is None:
                first_equal=n
            if emit==n:
                chosen=overlay.copy()
    assert overlay and not diff
    assert overlay==read_update_journal(folder/'writes.bin',parts)
    if emit is not None:
        assert chosen is not None and 0<emit<n
        save_volatile_journal(folder/f'cut-{emit}.bin',chosen)
    return dict(**({'old_rb_extent_commands_sectors':rb_writes} if full88 else {}),trace=file_hash(folder/'oem.mmc'),journal=file_hash(folder/'writes.bin'),
                commands=n,total_sectors=total,distinct=len(overlay),initial_diff=initial,
                mismatch_commands=history[True],first_equal=first_equal,peak_diff=maximum,
                windows=len(windows),first=windows[:3],middle=windows[len(windows)//2:len(windows)//2+2],
                last=windows[-3:])


if __name__=='__main__':
    print(json.dumps(analyze(LAB,[PREPARED]),indent=2))
