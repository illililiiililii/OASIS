"""Strict synthetic TLS/AAP phone and real ARM decoder DLLs. No physical USB."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import re
from zlib import crc32
import os
from unicorn.arm_const import UC_ARM_REG_SP
from oasis41_chain import Timed,run
from emulate_ce_usb import TlsUsbClient
from verify_ff10 import Native,BASE


def ping_id(index):
    # AAP ping timestamp is a protobuf varint.
    value=index+1
    data=bytearray()
    while value>=128:
        data.append((value&127)|128)
        value>>=7
    data.append(value)
    return bytes(data)


class Phone(Timed):
    loaded=False
    LoadLibraryW=Native.LoadLibraryW
    GetProcAddressW=Native.GetProcAddressW
    FreeLibrary=Native.FreeLibrary
    mount=Native.mount

    def send_video(self,index):
        self.sent=perf_counter_ns()
        # The inherited focus probe assumes audio is denied. This peer
        # already owns USB focus, so use an independent AAP ping instead.
        wait=self.focus_probe
        self.focus_probe=False
        super().send_video(index)
        self.focus_probe=wait
        if wait:
            self.service_frame(bytes([0,11,8])+ping_id(index))

    def dispatch_secure(self,channel,flags,message):
        if self.focus_probe and channel==0 and message[:2]==bytes([0,12]):
            assert message==bytes([0,12,8])+ping_id(len(self.control_order))
            self.control_order.append((self.video_acks,self.projected))
            assert self.task and self.handles[self.ready][1]
            self.cpu.emu_stop()
            return
        return super().dispatch_secure(channel,flags,message)

    def video_reply(self,flags,message):
        if self.started_video and message[:2]==b'\x80\x04':
            self.ack_ms.append((perf_counter_ns()-self.sent)/1e6)
        return super().video_reply(flags,message)

    def StretchDIBits(self,dc,x,y,width,*_):
        sp=self.cpu.reg_read(UC_ARM_REG_SP)
        bits=self.word(sp+20)
        size=800*480*(4 if self.rejected_rgb565 else 2)
        self.checks.append(crc32(self.cpu.mem_read(bits,size)))
        return TlsUsbClient.StretchDIBits(self,dc,x,y,width)


def exercise(dll,creds,ctx,frames,phone=Phone):
    checks=None
    for mode in ('scalar','control','missing','symbol','split','damage','reject'):
        data=frames.copy()
        if mode=='split':
            data=[frames[0][:27],frames[0][27:35],frames[0][35:]]+frames[1:]
        if mode=='damage':
            data=frames[:3]+[b'\0\0\1\xe5\x10',b'\0\0\1\x41\x80']+frames[:7]
        g=phone(dll,creds,ctx,data,False,False)
        g.mode,g.user_exit,g.slot_count=mode,True,4
        g.reject_rgb565=mode=='reject'
        g.checks=[]
        g.ack_ms=[]
        g.focus_probe=mode=="control"
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        try:
            g.attach()
        except Exception:
            print(g.debug[-7:],flush=True)
            raise
        assert g.run(g.entry,(BASE,0,0))==1
        print(mode,g.authenticated,g.projected,g.video_acks,g.replied,g.retired,g.peak_bytes,
              len(g.allocations),len(g.touch_reports),[s for s in g.debug if 'O47' in s],flush=True)
        print('ack_ms',mode,[round(x,1) for x in g.ack_ms],g.control_order,len(g.accepted),flush=True)
        if mode=='control':
            assert g.control_order==[(i,i) for i in range(12)]
        assert g.authenticated and g.replied and g.retired and not g.allocations and not g.loaded
        assert g.video_acks==len(data) and g.projected==(10 if mode=='damage' else 12)
        assert g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert any('O47 scalar ready' in s for s in g.debug)==(mode not in ('missing','symbol'))
        if mode=='scalar':
            checks=g.checks
            log=Path('docs/research/gd13my-hardware-acceleration/oasis46/sw46.txt').read_text()
            assert checks==[int(x,16) for x in re.findall(r'rgb565=([0-9a-f]{8}) CRC_OK',log)[:12]]
            print('crc',checks,flush=True)
        elif mode=='damage':
            assert g.checks==checks[:3]+checks[:7]
        elif mode=='reject':
            assert g.rejected_rgb565
        else:
            assert checks==g.checks


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='oasis47-') as tmp:
        run(Path(tmp),Path(os.environ['LOCALAPPDATA'])/'i30-gd13my/aare-build',True,candidate=exercise)
