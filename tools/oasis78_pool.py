"""Offline guard around real .061 ARM routines. Synthetic mapped pages only.
An instance belongs to one exclusive scratch pool. Never authorizes physical reuse.
"""
from struct import iter_unpack
from oasis77_bridge import DSP, OUTPUT, owned_prefix, run as bridge
from oasis77_cache import run as video


def table_check(image, length, baseline):
    """The sandbox has only 16 coarse tables. Reject aliases even outside our VA."""
    root, leaves, counts = image
    if len(root)!=16384 or len(leaves)!=16384 or len(counts)!=16:
        raise ValueError('table shape')
    refs=set()
    for (entry,) in iter_unpack('<I',root):
        if not entry:
            continue
        table, offset = divmod(entry-0x22000001,1024)
        if offset or table not in range(16) or table in refs:
            raise ValueError('unknown or shared table')
        refs.add(table)
    for i,count in enumerate(counts):
        actual=0
        leaf=leaves[i*1024:i*1024+1024]
        for slot,(desc,) in enumerate(iter_unpack('<I',leaf)):
            if not desc:
                continue
            actual+=1
            if desc&4095 not in (0x801,0x802):
                raise ValueError('unknown PTE')
            span=65536 if desc&3==1 else 4096
            if span==65536:
                start=(slot&~15)*4
                if desc&0xf000 or leaf[start:start+64]!=desc.to_bytes(4,'little')*16:
                    raise ValueError('incomplete or misaligned large page')
            pa=desc&-span
            if pa+span>OUTPUT and pa<OUTPUT+length and baseline:
                raise ValueError('existing PA alias')
        if count!=actual or bool(count)!=(i in refs):
            raise ValueError('ownership count')


def snapshot(image):
    root,leaves,counts=image
    # Keep an immutable comparison point even if the next read reuses storage.
    if len(root)!=16384 or len(leaves)!=16384 or len(counts)!=16:
        raise ValueError('table shape')
    return bytes(root),bytes(leaves),tuple(counts)


class Pool:
    def __init__(self):
        self.state='idle'
        self.why=''
        self.calls=[]
        self.removed=0
        self.transactions=0

    def block(self, reason):
        self.state='isolated'
        self.why=self.why or reason
        return False

    def start(self):
        if self.state!='idle':
            raise RuntimeError('pool is not available')
        # A crash, missing callback or exception cannot make the pool available.
        self.state='pending'

    def rollback(self,base,mapped,read,invoke,log,n,auto,ok,address):
        self.start()
        if auto or ok or address!=0x55555555 or not 0<n<=770048 or log:
            return self.block('not an exclusive failed fixed request')
        try:
            base,mapped=snapshot(base),snapshot(mapped)
            table_check(base,n,True)
            table_check(mapped,n,False)
            span=owned_prefix(base,mapped,DSP,OUTPUT,n)
        except ValueError as exc:
            return self.block(str(exc))
        # Both callbacks can synchronously report isolation or another owner.
        # Never undo that decision with a later successful driver return.
        try:
            if (not span or span>n or read()!=mapped or self.state!='pending'
                    or self.calls or log):
                return self.block('no stable owned prefix')
            # Only before any dispatch. No equivalent read/lock exists on the vehicle.
            if invoke(0x102561b8,DSP,span)!=1 or self.state!='pending':
                return self.block('unmap failed')
            if (read()!=base or self.state!='pending' or self.calls or
                    log!=[(DSP,sum(base[2]))]):
                return self.block('translation or ledger mismatch')
        except BaseException:
            self.block('interrupted rollback')
            raise
        self.removed=span//4096
        self.state='tables restored'  # no permission to reuse or release pages
        return True

    def api(self,name,args,result):
        if name=='VirtualAllocEx':
            self.start()
        if name.startswith('Virtual'):
            self.calls.append((name,args,result))
            if not result:
                self.block(name)

    def accept(self,ok,va,pa,n):
        if not (self.state=='pending' and ok==1 and 0<va<1<<32 and not va%4096
                and pa==0x83600000 and 0<n<=6<<20 and va+n<=1<<32 and self.calls==[
                    ('VirtualAllocEx',(1,0,n,0x2000),va),
                    ('VirtualCopyEx',(1,va,0x42,pa>>8,n,0x604),1),
                    ('VirtualSetAttributes',(va,n,4,12),1)]):
            return self.block('mapping evidence')
        self.expected=('VirtualFreeEx',(1,va,0,0x8000),1)
        self.calls.clear()
        self.state='teardown'
        return True

    def release(self,ok):
        if self.state!='teardown' or ok!=1 or self.calls!=[self.expected]:
            return self.block('VA return not confirmed')
        self.calls.clear()
        self.state='idle'  # models only the sandbox VA table, with no DMA at all
        self.transactions+=1
        return True


def verify():
    for n,avail,pages in ((768000,16,187),(770048,1,181),(770048,0,0)):
        for adjacent in (False,True):
            if not avail and adjacent:
                continue
            for auto in (False,True):
                pool=Pool()
                done=bridge(n,avail,neighbour=adjacent,auto=auto,guard=pool)
                assert done==bool(pages and not auto)
                assert pool.removed==(0 if auto else pages)
                assert pool.state==('tables restored' if done else 'isolated')
    for n in (768000,770048,829440):
        for fail in (None,'VirtualCopyEx','VirtualSetAttributes','VirtualFreeEx'):
            pool=Pool()
            attempts=video(fail,n,guard=pool)
            assert pool.transactions==(0 if fail else 2)
            assert pool.why==(fail or '')
            assert len(attempts)==(2 if not fail else int(fail=='VirtualFreeEx'))
            if fail:
                assert pool.state=='isolated'
                assert not any(c[0]=='VirtualFreeEx' for c in pool.calls) or fail=='VirtualFreeEx'


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    verify()
    print('10 Bridge / 12 VID; physical reuse: 0')
