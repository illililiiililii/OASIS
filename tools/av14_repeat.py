"""Two same-session reverse transitions on the retained-layout virtual phone."""
import sys
from av14_active import Active, trial
from gd13my_mmio import ReadOnlyHsMmc
from view_gd13my import DISK_START_LBA
from hashlib import sha256

PAGE = 469699
PIN = '753e88bc4a0ae8ae170f7e00f9a06a9e5d547a6001d8529b8c3d7729a1b05254'


class Repeated(Active):
    returns14 = 0

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        card = self.card
        if type(card) is not ReadOnlyHsMmc or card.first_lba != DISK_START_LBA:
            raise ValueError('Wrong virtual disk')
        issue = card.write

        def observe(offset, size, value):
            if self.active13 and offset==0x10c and size==4 and value & (1<<21) and card.state==4:
                cmd = value>>24 & 63
                if cmd in (17,18):
                    arg = card.read(0x108,4)
                    count = card.read(0x104,4)>>16 if cmd==18 else 1
                    if arg<PAGE+8 and arg+count>PAGE:
                        issue(offset,size,value)
                        lo = (PAGE-arg)*512
                        matched = lo>=0 and sha256(card.payload[lo:lo+4096]).hexdigest()==PIN
                        self.log13('page_read',lba=arg,count=count,matched=matched)
                        return
            return issue(offset,size,value)

        card.write=observe

    def log_milestone(self, stage, **evidence):
        super().log_milestone(stage, **evidence)
        if stage!='camera-projection-visible':
            return
        self.returns14 += 1
        self.log13('return_blue',cycle=self.returns14)
        if self.returns14==1:
            self.stage='rearm14'
            self.phone_port.after_reverse=False
            self.phone_port.frames=self.phone_port.sent+6
            self.ready14=self.phone_port.sent
            self.match14=None

    def inspect_projection(self):
        if self.stage=='rearm14' and not self.armed14:
            pixels=self.projection_pixels()
            if (self.phone_port.acks>self.ready14 and pixels and
                    all(r<35 and g>210 and b<35 for r,g,b in pixels)):
                self.log13('between_green')
                self.armed14=True
            elif self.phone_port.acks>=self.phone_port.frames:
                raise ValueError('No green feedback between cycles')
        return super().inspect_projection()


if __name__=='__main__':
    trial.VirtualTiming=Repeated
    sys.exit(trial.main('control14',sys.argv[1]))
