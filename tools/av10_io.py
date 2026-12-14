"""Single fault in volatile .061 MMC only. No host sleep or backing file changes."""
from gd13my_mmio import ReadOnlyHsMmc


def inject(base, first, mode, delay=16384, *, sectors=152767):
    if mode not in ('short','delay','control') or first<=0 or delay<=0 or sectors<=0:
        raise ValueError('Bad fault parameters')

    class Probe(base):
        pending = None
        fired = False
        retry = None

        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            card = self.card
            if type(card) is not ReadOnlyHsMmc or not hasattr(card,'overlay'):
                raise ValueError('Not a volatile MMC bench')
            self.issue = card.write
            card.write = self.intercept

        def intercept(self,offset,size,value):
            card = self.card
            if self.pending and offset in (0x108,0x104,0x10c,0x10,0x12c):
                self.record('cancelled',register=offset)
                self.pending = None
            if offset==0x10c and size==4 and value & (1<<21) and card.state==4:
                cmd = value>>24 & 63
                arg = card.read(0x108,4)
                block = card.read(0x104,4)
                count = block>>16 if cmd==18 else 1
                if cmd in (17,18) and arg<first+sectors and arg+count>first:
                    if self.retry==arg:
                        self.record('retry',sector=arg)
                        self.retry = None
                    if self.step>=1 and not self.fired and not card.payload and card.write_lba is None:
                        self.fired = True
                        self.record('rb-read',sector=arg,count=count,mode=mode)
                        if mode=='delay':
                            self.pending = (self.clock_ticks()+delay,arg,block,value)
                            return
                        if mode=='short':
                            self.retry = arg
                            backing = card.image

                            class ShortRead:
                                seek = staticmethod(backing.seek)

                                @staticmethod
                                def read(n):
                                    return backing.read(n)[:-1]

                            card.image = ShortRead()
                            try:
                                self.issue(offset,size,value)
                                self.record('short-result',status=card.read(0x130,4))
                            finally:
                                card.image = backing
                            return
            self.issue(offset,size,value)

        def poll_devices(self,cpu):
            if self.pending and self.clock_ticks()>=self.pending[0]:
                _,arg,block,value = self.pending
                self.pending = None
                if (self.card.read(0x108,4), self.card.read(0x104,4), self.card.state)!=(arg,block,4):
                    raise ValueError('MMC changed while waiting')
                self.issue(0x10c,4,value)
                if self.dma is not None:
                    self.dma.service()
                self.record('release',sector=arg)
            super().poll_devices(cpu)
    return Probe
