"""PC transport equivalence from CBW through the last packet and CSW."""
import unittest
from check89_window import TemporaryFile,ReadOnlyUsbStorage,Window89,cbw,pack,sha256,check_empty
from check89_window_oem import alignment,HOME,OPS,STOCK,MEDIA,OEM,REPLAY,BUILD,bind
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
        self.check_target(True,'enhanced89selectW',1988,128,1048576)
        self.check_target('priority','enhanced89firstW',1988,128,1048576)

    @unittest.skipUnless((HOME/'enhanced89slimA/install-prepared/report.json').is_file(),
                         'requires compact stopped run')
    def test_compact_gate(self):
        self.check_target('compact','enhanced89slimW',1760,127,245760)

    def check_target(self,profile,tag,total,completed,tail):
        self.assertEqual(selection(profile)[0],HOME/tag)
        for side in ['install','restore']:
            path=HOME/tag/(side+'-prepared')
            args=['observe',OPS,'--frame',path/'oem.png','--disk',STOCK,'--media',MEDIA,
                  '--volatile-writes','--trace-installer',OEM/'install.exe',
                  '--ram-journal',path/'writes.bin','--staged-usb-32k','--stop-after','prepared',
                  '--seconds',3000,'--boot-clock-mhz',4.5,
                  '--ui-replay',REPLAY if side=='install' else path.parent/'consent.json',
                  '--usb-disk',BUILD/'oem-full-execution/stock-usb.img',
                  '--staged-usb',selection(profile)[1][int(side=='restore')]]
            args=list(map(str,args))
            prev=bind(args)
            if side=='install':
                self.assertEqual(prev['scsi']['28'],total)
                old=prev['recent_block_transfers']
                full=[dict(x,data_sent=x['requested_bytes'],status_sent=13) for x in old]
                self.assertEqual(alignment(old,full),dict(ranges=128,tags=True,complete=completed,last_seen=tail))
                for i,k in [(10,'lba'),(1,'status_sent'),(-1,'status_sent'),(-1,'data_sent'),(-1,'requested_bytes')]:
                    bad=[x.copy() for x in full]
                    bad[i][k]-=1
                    with self.assertRaises(AssertionError):alignment(old,bad)
                wrong=args.copy()
                wrong[-1]=str(selection(True if profile=='compact' else 'compact')[1][0])
                with self.assertRaises(AssertionError):bind(wrong)
            else:
                self.assertIsNone(prev)
            for k,bad in [('--seconds','3001'),('--ram-journal','.'),('--disk','.'),
                          ('--staged-usb','.'),('--stop-after','applied')]:
                altered=args.copy()
                altered[altered.index(k)+1]=bad
                with self.assertRaises((ValueError,AssertionError)):bind(altered)
