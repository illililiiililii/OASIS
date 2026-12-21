"""ARM validation. Model only storage, time and OS APIs. Never treat ticks as measurements."""
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates43_arm import Gate,ROOT
from gates46_media import SW,ROOT as HOME,validate


class Choice(Gate):
    def __init__(self,exe,markers,fault=''):
        self.markers=set(markers)
        super().__init__(exe,fault)

    def GetFileAttributesW(self,p,*_):
        return 32 if self.utf16(p)[len(ROOT):] in self.markers else 0xffffffff

    def CreateFileW(self,path,access,share,security,creation,flags,template):
        if access==0x80000000:
            assert self.utf16(path) in (ROOT+m for m in self.markers)
            assert share==1 and creation==3 and 31 not in self.opened
            self.opened.add(31)
            return 31
        return super().CreateFileW(path,access,share,security,creation,flags,template)

    def GetFileSize(self,h,hi,*args):
        if h==31:
            self.write32(hi,0)
            return int(self.fault=='size')
        return super().GetFileSize(h,hi,*args)


def test():
    folder=HOME/'mid46/USB'
    validate(folder,'mid')
    exe=folder/'OASIS43/sw_decode_bench.exe'
    assert sha256(exe.read_bytes()).hexdigest()==SW
    for fault,code in [('internal',80),('alias',80),('nonusb',80),('used',82),('missing',81),
                       ('short',91),('flush',91),('readback',91),('low',20)]:
        Choice(exe,[],fault).run_gate(code)
    for markers in [('BASE.RUN','FAST.RUN'),('LONG.RUN','MID.RUN')]:
        assert b'FAIL mode ' in Choice(exe,markers).run_gate(20)
    assert b'FAIL mode_size' in Choice(exe,['FAST.RUN'],'size').run_gate(20)
    for duration,gops in [([],1),(['MID.RUN'],20),(['LONG.RUN'],150)]:
        for method,mask in [([],15),(['BASE.RUN'],5),(['FAST.RUN'],10)]:
            log=Choice(exe,duration+method+['STOP']).run_gate(20)
            assert f'mask={mask} hz=1000 gops={gops} '.encode() in log
            assert b'FAIL stop_budget' in log and b' OPEN ' not in log
    for key in ['BASE','FAST','PAIR']:
        markers=[] if key=='PAIR' else [key+'.RUN']
        log=Choice(exe,markers).run_gate(0)
        (HOME/(key+'.arm')).write_bytes(log)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    test()
