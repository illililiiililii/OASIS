"""OASIS lab only. Boot the installed A004-A009 sectors, no persisted overlay or phone identity."""
import argparse
from hashlib import sha256
from io import RawIOBase
import json
import os
import sys

from pyfatfs.PyFatFS import PyFatBytesIOFS
from oasis30_cycle import A004_ROOT, A004_MANIFEST, A004_PINS, lab
from oasis32_package import AFTER, DRIVER
from oasis32_av import NAV, NEW
from oasis34_package import NEW as SIX, REAR
from oasis35_package import PIN as UTC_DRIVER
from oasis33_package import PIN as A005_DRIVER

RUN = A004_ROOT.parent/'cycle-A004'
ROM = lab.BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'


class Partition(RawIOBase):
    """512-byte copy-on-write overlay for a single FAT partition."""
    def __init__(self, image, lbounds, sectors, allow=False):
        self.allow=allow
        self.image, self.changes = image, sectors
        self.first, last = lbounds
        self.size = (last-self.first+1)*512
        self.pos = 0

    def readable(self): return True
    def writable(self): return bool(self.allow)
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, offset, whence=0):
        new = (0, self.pos, self.size)[whence] + offset
        if not 0 <= new <= self.size:
            raise ValueError('Outside partition')
        self.pos = new
        return new

    def sector(self, lba):
        if lba in self.changes:
            return self.changes[lba]
        self.image.seek((lba-lab.DISK_START_LBA)*512)
        data = self.image.read(512)
        if len(data)!=512:
            raise IOError('Short sector')
        return data

    def read(self, size=-1):
        n = self.size-self.pos
        end = self.pos + (n if size<0 else min(size,n))
        result = bytearray()
        while self.pos < end:
            i, start = divmod(self.pos,512)
            length = min(512-start,end-self.pos)
            result.extend(self.sector(self.first+i)[start:start+length])
            self.pos += length
        return bytes(result)

    def write(self, data):
        if not self.allow or self.pos+len(data)>self.size:
            raise ValueError('Partition overrun')
        used=0
        while used<len(data):
            i, start = divmod(self.pos,512)
            length = min(512-start,len(data)-used)
            lba = self.first+i
            raw = bytearray(self.sector(lba))
            raw[start:start+length]=data[used:used+length]
            self.changes[lba] = bytes(raw)
            self.pos+=length
            used+=length
        return used


def seed(image, journals, identity=False, usb_audio=False, av=False, a005=False,a006=False,rear=False,utc=False,a008=False,dd_chain=False,*,service=False,a009=False):
    if a009:
        if a008 or not service:
            raise ValueError("A009 requires its own offline journals")
        a008 = True
    if service and not a008:
        raise ValueError('Offline CA requires A008')
    if a008 and (not __debug__ or av or a005 or a006 or rear or utc or journals != installed(a008=not a009,service=service,a009=a009)):
        raise ValueError('A008 requires its reviewed OEM journals alone')
    if dd_chain and not a008:
        raise ValueError('chain requires A008')
    image.seek(0)
    parts = lab.disk_partition_ranges(image.read(512))
    sectors = {}
    for path,pin in journals:
        assert lab.file_hash(path)==pin
        sectors.update(lab.read_update_journal(path,parts))
    def mount(index,allow=False):
        return PyFatBytesIOFS(Partition(image,parts[index]['lba'],sectors,allow))
    folder='/Application/NAVI/'
    with mount(0,identity) as fs:
        assert not fs.exists('/i30-aa-safe.opt')
        driver=UTC_DRIVER if utc else REAR[DRIVER] if rear else SIX[DRIVER] if a006 else A005_DRIVER if a005 else NEW[DRIVER] if av else AFTER
        if a008:
            from oasis40_package import NEW as integrated, DLL, SERVICE, FOLLOW
            if service:
                integrated = FOLLOW if a009 else SERVICE
            driver = integrated[DRIVER]
            for key in (NAV, DLL):
                assert sha256(fs.readbytes(folder+key.split('/')[-1])).hexdigest() == integrated[key]
        elif av or a005 or a006 or rear or utc:
            assert sha256(fs.readbytes(folder+'i30nav.dll')).hexdigest()==(REAR if rear or utc else SIX if a006 else NEW)[NAV]
        assert sha256(fs.readbytes(folder+'i30usb.dll')).hexdigest()==driver
        if identity:
            from phone20 import bench_files
            files = bench_files() if identity is True else identity
            needed = ('i30-aare-client.pem','i30-aare-client-key.pem')
            if not service:
                needed += ('i30-aare-ca.der','i30-aare-peer-sha256.txt')
            assert set(files) >= set(needed)
            for name in needed:
                assert not fs.exists(folder+name) and files[name]
                fs.writebytes(folder+name,files[name])
    if identity:
        with mount(0) as fs:
            for name in needed:
                assert fs.readbytes(folder+name)==files[name]
            if service:
                for name in ('i30-aare-ca.der', 'i30-aare-ca.pem', 'i30-aare-peer-sha256.txt'):
                    assert not fs.exists(folder+name)
            assert sha256(fs.readbytes(folder+'i30usb.dll')).hexdigest()==driver
            if a009:
                for key in (NAV, DLL):
                    assert sha256(fs.readbytes(folder+key.split('/')[-1])).hexdigest() == integrated[key]
    with mount(2,usb_audio or dd_chain) as fs:
        if a008:
            assert not fs.exists('/i30-aa-accel.opt')
            if dd_chain:
                fs.writebytes('/i30-aa-accel.opt', b'D')
        marker='/i30-aa-usb-audio.opt'
        if usb_audio and not fs.exists(marker):
            fs.writebytes(marker,b'')
        assert fs.isfile(marker)==usb_audio
        assert not fs.exists('/i30-aa-neon-bgra.opt')
    if dd_chain:
        with mount(2) as fs:
            assert fs.readbytes('/i30-aa-accel.opt') == b'D'
    return sectors


PINS = ('8f3241bfefbc685820827f5b543e0338f6e95765534901249814b8e25fa24970',
        'efa2d49676d20f7f84479f718d205397f423a700baf9179b420dd7ffa0f4784b',
        '5d57b4e6115d864b072b98184e91c3e0480a837e38a0b7b907c7837ccfc735e4')


WAKE_PINS=('2e7b88b8f92ed89b246f17d7f692731013614fd9cde4fc7a5a31b95b929335b2',
           'b23f89a67755cf60fc3e3e7dbc3b35513ff7f988c175adbb8f98a7d1ec0a9de3',
           'aed39e2a75897166d9d7631f8058d7bb0dd29dad25b4d60e92979398d54e157a')


AV_JOURNALS=('a135ddce60a30d6c70d6cb13057b49260d27673fe3599a64e20840afe20ab8b6',
             '34e2a84bf6bd57fcc8e58359a1f971cb57b3bc10212ce23821c1a79a2259d282',
             '46827602aef9291620d0fefbdc066abc94cc212c23809514874dfe5586dd19e1')


REAR_JOURNALS=('d160a3272eba16be75b0413be9f8ec183704b5a0d1897715c6d6b92803b3d552',
               'f8057ec9f89c2448faa442c601e7788662f1b9d22982a05d044fbc2c08f6e844',
               'a6066d58dda7aa67fbd72de8ee8e2266e640c4f76d73d658050a403fd56b3e1c')
A006_JOURNALS=('6d570c4d29c3b64e0d07f533c2755c297e7f91cc078cc24cc222275979c0cfd7',
               '26faba459bfedc7a014c516b4a6cf5db033b14f1aa637eb8627c4445b8b5e5aa',
               'ef4743d36b29c0a15381e83c4b59b545639f96a8da7f4aef6df5f773afe563eb')
A005_JOURNALS=('3a858feb973a462c64a431a3b70a7b6a27cd68dca84616f1a2b118c8076482c2',
               'ac867c6c4c1422509f28f314f294f0091b42b28fe920c3f09c82d2af3223f360',
               '73e6042e85e00a4929104b85307b1111060c6893b534b29a218419939e2a7f64')


UTC_JOURNALS=('07cdb9106062a7be959064936a8590ef0d6b32e642d34334f8b7735e6996f896',
              '5da1a84874fc96bc09128ea7f6ad23ce3c75ea1b36c737895519117decf8c14d',
              '16127e6587d6872ae828103d0349a93f68743928197ec87e2ddeef274a9e2b7e')


def installed(wake=False,av=False,a005=False,a006=False,rear=False,utc=False,a008=False,*,service=False,a009=False):
    if a009:
        if a008 or not service:
            raise ValueError("A009 requires its own offline journals")
        a008 = True
    if service and not a008:
        raise ValueError('Offline CA requires A008')
    if sum((wake,av,a005,a006,rear,utc,a008))>1:
        raise ValueError('Conflicting images')
    source=A004_ROOT.parent/'cycle-A004-wake' if wake else RUN
    pins=WAKE_PINS if wake else PINS
    if av:
        source,pins=A004_ROOT.parent/'cycle-A004-av',AV_JOURNALS
    if a005:
        source,pins=lab.WORK/'astra33/cycle-A005',A005_JOURNALS
    if a006:
        source,pins=lab.WORK/'astra34/cycle-A006',A006_JOURNALS
    if rear:
        source,pins=lab.WORK/'astra34/cycle-A006-rear',REAR_JOURNALS
    if utc:
        source,pins=lab.WORK/'astra35/cycle-A007',UTC_JOURNALS
    if a008:
        from oasis40_cycle import selection
        _, _, _, _, source, pins = selection(service, a009=a009)
    if len(pins)!=3:
        raise ValueError('No reviewed installation journals for this profile')
    return [(source/('install-'+stage)/'writes.bin',pin) for stage,pin in
            zip(('prepared','applied','cold'),pins,strict=True)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--utc',action='store_true')
    parser.add_argument('--rear',action='store_true')
    parser.add_argument('--a006',action='store_true')
    parser.add_argument('--a005',action='store_true')
    parser.add_argument('--av',action='store_true')
    parser.add_argument('--wake',action='store_true')
    parser.add_argument('--phone',action='store_true')
    parser.add_argument('--usb-audio',action='store_true')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--service', action='store_true', help='Check the A008 offline CA journals in RAM')
    args=parser.parse_args()
    if not __debug__ or lab.disk_usage(lab.WORK).free<10*1024**3 or args.usb_audio and not args.phone:
        raise ValueError('Check assertions, scratch space and phone mode')
    if args.service and not args.check:
        raise ValueError('Use --service with --check only')
    import view_gd13my as viewer
    assert lab.file_hash(ROM)=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    journals=installed(args.wake,args.av,args.a005,args.a006,args.rear,args.utc,args.service,service=args.service)
    from oasis30_cycle import WAKE_ROOT,WAKE_MANIFEST,WAKE_PINS as archive
    root,manifest,pins=(WAKE_ROOT,WAKE_MANIFEST,archive) if args.wake else (A004_ROOT,A004_MANIFEST,A004_PINS)
    if args.service:
        from oasis40_cycle import selection
        root, drivers, manifest, pins, _, _ = selection(True)
    if args.utc:
        from oasis30_cycle import UTC_ROOT,UTC_MANIFEST,UTC_PINS
        root,manifest,pins=UTC_ROOT,UTC_MANIFEST,UTC_PINS
    if args.rear:
        from oasis30_cycle import REAR_ROOT,REAR_MANIFEST,REAR_PINS
        root,manifest,pins=REAR_ROOT,REAR_MANIFEST,REAR_PINS
    if args.a006:
        from oasis30_cycle import A006_ROOT,A006_MANIFEST,A006_PINS
        root,manifest,pins=A006_ROOT,A006_MANIFEST,A006_PINS
    if args.a005:
        from oasis30_cycle import A005_ROOT,A005_MANIFEST,A005_PINS
        root,manifest,pins=A005_ROOT,A005_MANIFEST,A005_PINS
    if args.av:
        from oasis30_cycle import AV_ROOT,AV_MANIFEST,AV_PINS
        root,manifest,pins=AV_ROOT,AV_MANIFEST,AV_PINS
    with lab.hold(lab.STOCK,lab.MEDIA,journals):
        with lab.bind(root,manifest):
            snapshot=lab.inspect(journals,candidate=root/'USB/GD13MY',archive_pins=pins)
            assert json.loads(json.dumps(snapshot))==json.loads((journals[-1][0].parent.parent/'install-cold.json').read_bytes())
        with lab.STOCK.open('rb') as a, lab.MEDIA.open('rb') as m:
            sectors=seed(viewer.AppPartitionOverlay(m,a),journals,args.phone,args.usb_audio,args.av,args.a005,args.a006,args.rear,args.utc,
                         a008=args.service,dd_chain=args.service,service=args.service)
        print(json.dumps(dict(installed=drivers[DRIVER] if args.service else UTC_DRIVER if args.utc else REAR[DRIVER] if args.rear else SIX[DRIVER] if args.a006 else A005_DRIVER if args.a005 else NEW[DRIVER] if args.av else AFTER, private=args.phone, usb_audio=args.usb_audio,
                              sectors=len(sectors), journals=[pin for _,pin in journals])),flush=True)
        if args.check:
            return

        class Installed(viewer.ReadOnlyHsMmc):
            def __init__(self,image,**kw):
                super().__init__(image,**kw)
                assert image.media.name==str(lab.MEDIA) and image.app.name==str(lab.STOCK)
                self.initial_sectors=sectors
        viewer.ReadOnlyHsMmc=Installed
        sys.argv=[sys.argv[0],'--image',str(ROM),'--disk',str(lab.MEDIA),'--app-volume',str(lab.STOCK),
                  '--output-dir',str(A004_ROOT.parent/'live'),'--micom-display','navi','--assist-navi-start',
                  '--assist-touch-calibration','--auto-calibrate','--software-gl-app',str(lab.NAV),
                  '--virtual-radio','--virtual-dmb','--virtual-camera','--virtual-bluetooth',
                  '--guest-clock-mhz','4.5','--usb-clock-mhz','4.5','--seconds','5400','--host-filetime']
        if args.phone:
            from phone20 import libusb_path
            sys.argv+=['--usb-port','1-1','--usb-on-test','--libusb',str(libusb_path())]
        viewer.main()


if __name__=='__main__':
    main()
