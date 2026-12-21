"""PC only. .061 empty-APP Explorer rig, no installer. USB writes go to RAM."""
import os
import struct
import sys
from oasis29_explorer import (bench, bind, file_hash, read_share, WORK, BUILD,
                              CLOCK, OEM, ROM_SHA256)
from oasis26_oem import MEDIA
from gd13my_usb_storage import ReadOnlyUsbStorage
from gd13my_musb import (HostMusb, DMA_CONTROL, DMA_STRIDE, DMA_IRQ_ENABLE,
                         DMA_TRANSMIT, DMA_MODE1, DMA_ENABLE, DMA_INTR, INTRTX)


class LogBus(HostMusb):
    """Model the otherwise unsupported full-packet WRITE10 data phase only."""
    def service_dma(self, channel):
        reg=DMA_CONTROL+DMA_STRIDE*channel
        bank=super(HostMusb,self)
        control=bank.read(reg,2)
        mask=DMA_MODE1|DMA_TRANSMIT|DMA_ENABLE
        if control & mask != mask or self.transport.pending is None:
            return super().service_dma(channel)
        ep=(control>>4)&15
        port=self.endpoints[ep]
        address,count=bank.read(reg+4,4),bank.read(reg+8,4)
        size=port.read(0)&2047
        contains,read,_=self.dma_memory
        assert self.connected and ep and not port.output and size==512 and count and not count%size
        assert not address%4 and contains(address,count) and port.read(10,1)&15==1
        for i in range(0,count,size):
            self.transport.write(1,bytes(read(address+i,size)))
        bank.write(reg,2,control & ~DMA_ENABLE)
        bank.write(reg+4,4,address+count)
        bank.write(reg+8,4,0)
        self.trace_dma['mode1_tx_completed']+=1
        if control & DMA_IRQ_ENABLE:
            bank.write(DMA_INTR,1,self.data[DMA_INTR]|(1<<channel))
        self.interrupt(INTRTX,1<<ep)


PIN = '0ee2a0a0e12a27261f937a1cb1108dc107b8bec05f2cc4cfc73eff87b49de27b'


class Scratch(ReadOnlyUsbStorage):
    def __init__(self, image):
        super().__init__(image)
        self.controller=LogBus(self, trace_dma=True)
        self.overlay = {}
        self.pending = None

    def reset(self):
        super().reset()
        self.pending = None

    def command(self, cdb, size):
        data = super().command(cdb, size)
        if data and cdb[0] in (0x1a,0x5a):
            return data.replace(b'\x80',b'\x00')
        if data and cdb[0] in (0x28,0xa8):
            lba, n = self.reads[-1]
            return b''.join(self.overlay.get(lba+i,data[i*512:i*512+512]) for i in range(n))
        return data

    def write(self, endpoint, data):
        if self.pending is not None:
            tag, lba, size, payload = self.pending
            assert endpoint == 1 and data and len(data)+len(payload)<=size
            payload.extend(data)
            if len(payload)==size:
                for i in range(size//512):
                    self.overlay[lba+i]=bytes(payload[512*i:512*i+512])
                assert len(self.overlay)<=8192
                for block,data in self.overlay.items():
                    if data.startswith(b'OASIS43 '):
                        record=b''.join(self.overlay.get(block+i,b'') for i in range(64))
                        (self.folder/(str(block)+'.usb')).write_bytes(record.split(b'\0')[0])
                self.pending=None
                self.incoming.append(struct.pack('<4sIIB',b'USBS',tag,0,0))
            return
        if len(data)==31 and data[15]==0x2a:
            assert endpoint==1 and not self.incoming and data[:4]==b'USBC'
            tag,size=struct.unpack_from('<II',data,4)
            lba=int.from_bytes(data[17:21],'big')
            n=int.from_bytes(data[22:24],'big')
            assert data[12:15]==b'\0\0\x0a' and 0<size==n*512<=1048576 and lba+n<=self.blocks
            self.commands['2a']+=1
            self.pending=(tag,lba,size,bytearray())
            self.transfers.append(dict(tag=tag,opcode='2a',requested_bytes=size,data_sent=0,status_sent=0))
            return
        super().write(endpoint,data)


def main(*, sw44=False, ram44=False, compare45=False, sw46=False, gate47=False, study48=None, arena48=None):
    if not __debug__ or len(sys.argv)!=3 or not all(s.isalnum() for s in sys.argv[1:]):
        raise ValueError('bundle and fresh run ID')
    assert sum((sw44,ram44,compare45,sw46,gate47))<=1
    root=WORK/('astra46' if sw46 else 'astra45' if compare45 else 'astra44' if sw44 or ram44 else 'astra43')
    bundle,folder=[root/n for n in sys.argv[1:]]
    if gate47:
        from gates47_media import ROOT, validate
        bundle = ROOT/sys.argv[1]/'gate0_probe'
        folder = ROOT/sys.argv[2]
    if arena48:
        assert not any((sw44,ram44,compare45,sw46,gate47,study48))
        bundle,folder=[WORK/'astra48'/n for n in sys.argv[1:]]
    if study48:
        assert gate47 and study48 in ('control','probe')
        folder=WORK/'astra48'/sys.argv[2]
    folder.mkdir()
    pin='a9029adcc50958892cc32c4febb3999c0f45d894adccd75af26d345d6985fb24' if compare45 else PIN
    if arena48:
        pin=arena48
    if ram44:
        assert not sw44
        pin='c22080bbb6b0cd89d20def4e9e6b6fa881bbf2799e88da39190fa3901000dab3'
    if gate47:
        validate(bundle/'USB','gate0_probe')
        pin=file_hash(bundle/'manifest.json')
    if sw46:
        from gates46_media import validate
        validate(bundle/'USB','mid','pair')
        pin=file_hash(bundle/'manifest.json')
    if sw44:
        from gates44_media import validate
        validate(bundle/'USB','sw','mid')
        pin=file_hash(bundle/'manifest.json')
    assert file_hash(bundle/'manifest.json')==pin
    carrier=BUILD/'oem-full-execution/stock-usb.img'
    bare=WORK/'oasis29/bare29.img'
    bench.ROM_PATH=BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'
    assert file_hash(bench.ROM_PATH)==ROM_SHA256
    assert file_hash(CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(CLOCK)
    Scratch.folder=folder
    bench.ReadOnlyUsbStorage=Scratch
    start=bench.OemMediaRun.__init__
    def watch(run,*args,**kwargs):
        start(run,*args,**kwargs)
        if study48:
            from gates48_writes import instrument
            instrument(run,args[1],folder)
        # Common import veneers are identical. Match each EXE by its
        # separate entry point, never by shared import stubs.
        for exe in (bundle/'USB/OASIS43').glob('*.exe'):
            data=exe.read_bytes()
            points=[(exe.stem,None,None)]
            bench.trace_native_checkpoints(run,data,points,progress=folder/'native.jsonl')
    bench.OemMediaRun.__init__=watch
    service=bench.OemMediaRun.service_panel
    actions=[(3515346,25,467),(3714215,93,317),(4085081,190,348),
             (4331443,410,71),(4378152,18,12),(4441773,35,34),
             (4628205,35,71),(4681223,18,12),(4737327,35,34),
             (5050061,187,71),(5100259,18,12),(5167410,35,34)]
    if gate47:actions[-3]=(5050061,112,71)
    if sw44 or sw46:actions[-3]=(5050061,262,71)
    if ram44 or compare45 or arena48:actions[-3]=(5050061,35,71)
    if study48=='control':
        # Select the same EXE but never open the File menu.
        del actions[-2:]
    def navigate(run):
        if arena48 and not actions and run.clock_ticks()>=5650000:
            if run.clock_ticks()>=19000000 or any(
                    b'END OK' in f.read_bytes() or b'FAIL ' in f.read_bytes()
                    for f in folder.glob('*.usb')):
                run.send_panel_command(['stop'])
                return True
        if study48 and run.clock_ticks()>=5650000:
            run.send_panel_command(['stop'])
            return True
        if actions and run.clock_ticks()>=actions[0][0]:
            _,x,y=actions.pop(0)
            run.send_panel_command(['tap',str(x),str(y)])
        if not actions:
            return service(run)
    bench.OemMediaRun.service_panel=navigate
    panel=folder/'panel.txt'
    panel.write_text('\n'*len(actions))
    cmd=['--media',MEDIA,'--stock-launcher','--calibrate','--micom-stock-dir',OEM/'GD13MY',
         '--usb-disk',carrier,'--staged-usb',bundle,'--staged-usb-32k',
         '--boot-clock-mhz','32','--ui-control',panel,'--frame',folder/'oem.png',
         '--seconds','3000' if sw46 else '1800','--disk',bare,'--empty-app-diagnostic','--volatile-partition','2']
    if study48:
        cmd+=['--ram-journal',folder/'settings.bin']
    with read_share(MEDIA),bind(bundle,pin) as check,read_share(bare):
        sys.argv[1:]=list(map(str,cmd))
        check()
        result=bench.main()
        check()
        return result


if __name__=='__main__':
    raise SystemExit(main())
