"""PC transport equivalence from CBW through the last packet and CSW."""
import unittest
from check89_window import TemporaryFile,ReadOnlyUsbStorage,Window89,cbw,pack,sha256,check_empty
from check89_window_oem import HOME,OPS,STOCK,MEDIA,OEM,REPLAY,BUILD,bind
from check89_factory_cycle import selection

def transfer(f,cls,count,mode,packet):
    port=cls(f,high_speed=packet==512)
    port.write(1,cbw(count))
    h=port.controller
    h.set_cable(True,high_speed=packet==512)
    h.write(0x114,2,packet)
    h.write(0x11c,1,0x21)
    mem=bytearray(512*count+32)
    addr=[]
    def write(k,data):
        assert len(data)==packet and 16<=k and k+len(data)<=len(mem)-16
        assert k==16+len(addr)*packet
        mem[k:k+len(data)]=data
        addr.append(k)
    h.dma_memory=(lambda k,n:16<=k<=len(mem)-16-n,None,write)
    length=512*count if mode else packet
    history=[]
    for k in range(16,len(mem)-16,length):
        h.write(0x208,4,k)
        h.write(0x20c,4,length)
        h.write(0x204,4,0x61d if mode else 0x619)
        h.write(0x116,2,0xc020 if mode else 0x8020)
        history.append((h.read(0x208,4),h.read(0x20c,4),h.read(0x200,1),h.read(4,2),h.read(0x116,2)))
        assert history[-1][:3]==(k+length,0,1),history[-1]
        assert history[-1][3:]==((0,0xc000) if mode else (2,0x8000))
        assert not h.pending_reads and not h.endpoints[1].input
    assert mem[:16]==mem[-16:]==bytes(16)
    f.seek(0)
    assert mem[16:-16]==f.read(count*512)
    assert port.read(0x81,packet)==pack('<4sIIB',b'USBS',209,0,0)
    check_empty(port)
    return port.report(),history,addr,sha256(mem).hexdigest()


class OemTransport(unittest.TestCase):
    def test_both_bulk_modes(self):
        root=HOME.parent/'astra89'
        self.assertTrue(__debug__ and root.resolve()==root)
        with TemporaryFile(dir=root) as f:
            f.write(bytes(range(256))*4096)
            f.flush()
            for count,p in ((9,64),(9,512),(2048,512)):
                for m in (False,True):
                    with self.subTest(mode=m,packet=p,count=count):
                        a=transfer(f,ReadOnlyUsbStorage,count,m,p)
                        self.assertEqual(a,transfer(f,Window89,count,m,p))
                        self.assertEqual(len(a[2]),count*512//p)
                        self.assertEqual(a[0]['bulk_dma'],{'mode%d_rx_completed'%m:1 if m else len(a[2])})

    @unittest.skipUnless((HOME/'enhanced89selectA/install-prepared/report.json').is_file(),
                         'requires the archived .061 run')
    def test_bench_gate(self):
        self.assertEqual(selection(True)[0],HOME/'enhanced89selectW')
        for side in ['install','restore']:
            path=HOME/'enhanced89selectW'/(side+'-prepared')
            args=['observe',OPS,'--frame',path/'oem.png','--disk',STOCK,'--media',MEDIA,
                  '--volatile-writes','--trace-installer',OEM/'install.exe',
                  '--ram-journal',path/'writes.bin','--staged-usb-32k','--stop-after','prepared',
                  '--seconds',3000,'--boot-clock-mhz',4.5,
                  '--ui-replay',REPLAY if side=='install' else path.parent/'consent.json',
                  '--usb-disk',BUILD/'oem-full-execution/stock-usb.img',
                  '--staged-usb',selection(True)[1][int(side=='restore')]]
            args=list(map(str,args))
            prev=bind(args)
            if side=='install':
                self.assertEqual(prev['scsi']['28'],1988)
                self.assertEqual(len(prev['recent_block_transfers']),128)
            else:
                self.assertIsNone(prev)
            for k,bad in [('--seconds','3001'),('--ram-journal','.'),('--disk','.'),
                          ('--staged-usb','.'),('--stop-after','applied')]:
                altered=args.copy()
                altered[altered.index(k)+1]=bad
                with self.assertRaises((ValueError,AssertionError)):bind(altered)
