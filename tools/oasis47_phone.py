"""Explicit PC-only Samsung test. No disk journal, captures or installed DLL edits."""
import os
from pathlib import Path
from hashlib import sha256
from queue import SimpleQueue
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic

from gd13my_guest_clock import install_test_filetime
from oasis32_view import ROM, lab, installed, seed, Partition, PyFatBytesIOFS
from oasis_live_phone import Samsung, v, AUTH
from oasis42_observe import Bulk

ROOT = lab.WORK/'astra47'
CODEC = lab.WORK/'accel9-ce/probe3/i30sf9.dll'
DRIVER = ROOT/'trial2-dev47-worker/i30usb.dll'
PINS = {CODEC:'7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0',
        DRIVER:'243f380f6df445232a9ccaf3f327ed5cabd3aa875a99f4e4bc0b27804b3ba290',
        ROM:'272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e',
        lab.CLOCK:'de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'}


class Trial(v.NativeMenuVideoRun):
    native_menu_touch = (399,401)
    first = None
    check = 0

    monitor = None
    trial_operator = None

    def service_idle_touch(self,timeout):
        # The frame publisher stops during CE idle. Accept a PC operator
        # request here too, without advancing the guest clock or faking input.
        if self.trial_operator:
            cmd=self.trial_operator.path/'input'
            if cmd.exists() and cmd.read_bytes().strip()==b'end':
                cmd.unlink()
                self.closing.set()
                print('operator end during idle',self.clock_ticks(),flush=True)
            elif getattr(self,'idle_controls54',False):
                # Use the normal operator queue even when CE stops publishing
                # frames. Only a real routed interrupt may resume the guest.
                intc=self.irq_controller
                timer=intc.sources[37]
                now=monotonic()
                if now>=getattr(self,'idle_report_at',0):
                    self.idle_report_at=now+5
                    print('idle54',round(now-self.start_wall,2),self.clock_ticks(),
                          intc.active,intc.routes_irq(37),timer.ticks_to_match(),
                          list(timer.data[i] for i in (0x18,0x1c,0x24)),flush=True)
                self.trial_operator.poll(self)
                if intc.pending():
                    return
        return super().service_idle_touch(timeout)

    def observe(self, cpu, lr):
        from gd13my_arm import translate
        def read(address, length):
            mapping = translate(cpu, address)
            if mapping and mapping.physical and self.contains_ram(mapping.physical,length):
                return bytes(cpu.mem_read(mapping.physical,length))
        self.monitor.install(cpu, lr, read)

    def report_media(self):
        if self.monitor:
            print("AAP counters",self.monitor.report(),flush=True)

    def flush_serial(self):
        self.uart.drain_diagnostics()

    def inspect_projection(self):
        self.next_frame_time = monotonic()+.18

    def publish_frame(self):
        if getattr(self,'integrated55',False):
            # Use the visible Home action once, without a second menu/AA tap.
            self.menu_requested=True
            self.auto_projection=True
            if not self.projection_tap_sent and self.navigation_ready and b'O54 D' in self.uart.output:
                self.tap(479,30)
                self.projection_tap_sent=True
                print('home55 launch',self.clock_ticks(),flush=True)
            if b'restarted' not in self.reasons55 and b'O55 restart won' in self.uart.output:
                self.reasons55.add(b'restarted')
                print('exit55 cancelled after new picture',self.clock_ticks(),flush=True)
            for reason in (b'stop',b'button',b'close',b'escape',b'toggle',b'signal'):
                if reason not in self.reasons55 and b'O55 exit '+reason in self.uart.output:
                    self.reasons55.add(reason)
                    print('exit55 ui',reason.decode(),self.clock_ticks(),flush=True)
        super().publish_frame()
        u = self.uart.output
        now = monotonic()
        if self.first is None and v.FIRST_FRAME in u:
            self.first = now
        if now >= self.check:
            self.check = now+8
            self.report_media()
            print(round(now-self.start_wall),self.clock_ticks(),self.projection_tap_sent,
                  dict(self.metrics.stats),[k for k,x in (
                      ('discovery',AUTH),('scalar',b'O47 scalar ready'),('bsd',b'O47 h264bsd'),
                      ('memory_fallback',b'O48 scalar memory fallback'),('frame',v.FIRST_FRAME),('bgra',b'O47 GDI32'),('goodbye',b'authenticated GOODBYE'),
                      ('read_deadline',b'USB read deadline reached'),('read_cancel',b'USB read cancelled'),
                      ('receive_failed',b'could not receive a protected AAP message'),
                      ('resume_timeout',b'event=projection_resume_frame_timeout_map_return'),
                      ('stop_exit',b'event=projection_peer_ended_map_return'),
                      ('out_stall',b'event=projection_usb_out_stalled_returning_map'),
                      ('local_exit',b'OASIS local GOODBYE sent'),('release',v.DISPLAY_RELEASED),('fault',b'FAULT:')) if x in u],
                  'idr',u.count(b'O47 waiting IDR'),u.count(b'O47 IDR restored'),flush=True)
        if self.trial_operator:
            self.trial_operator.poll(self)
        elif now-self.start_wall > 520 or (self.first and now-self.first > 150):
            self.closing.set()


def selection(args):
    if args == ['--samsung']:
        return ROOT,DRIVER,CODEC,PINS
    if args == ['--samsung','--dev48']:
        root=lab.WORK/'astra48'
        driver=root/'pc4-dev48-worker/i30usb.dll'
        codec=root/'pressure/i30sf48.dll'
        return root,driver,codec,{
            ROM:PINS[ROM], lab.CLOCK:PINS[lab.CLOCK],
            driver:'c32c959f57b904f4bb1b5b152ef08384c969d9eec03bf829a79e5355a65b5519',
            codec:'e864de269f7b881f045a3889091dcbe7d534ed09309957566d6559363db472f4'}
    if args == ['--samsung','--dev49']:
        root=lab.WORK/'astra49'
        driver=root/'trial2-dev49-worker/i30usb.dll'
        _,_,codec,old=selection(['--samsung','--dev48'])
        return root,driver,codec,{
            ROM:PINS[ROM], lab.CLOCK:PINS[lab.CLOCK], codec:old[codec],
            driver:'f3b0f62ee817a0035e60acab022d0c94c52beddc7986c555f4dc387185a48990'}
    raise ValueError('choose --samsung with optional --dev48 or --dev49')


def home_images(audio50, offline_mode, panel55, native55, *, map65=False):
    expected={}
    app55={}
    if audio50 in ('trace55','resume55','claim56','retire56','focus57'):
        import media17_lab
        integrated=offline_mode=="--home63"
        if integrated: offline_mode="--home62"
        app55=media17_lab.build(bluetooth=True,home54=True,home55=panel55,native55=native55,home56=offline_mode in ("--home56","--home58","--home59","--home60","--home61","--home62") or audio50 in ("retire56","focus57"),home58=offline_mode in ("--home58","--home59","--home60","--home61","--home62"),home59=offline_mode in ("--home59","--home60","--home61","--home62"),home60=offline_mode in ("--home60","--home61","--home62"),home61=offline_mode in ("--home61","--home62"),home62=offline_mode=="--home62",home63=integrated,map64=integrated and (map65 in (28,30,31,33,34,35,36,37,38,39,40,41,42,43,44) or sys.argv[1:2] in (["--backup64"],["--preview66"],["--menu80"])),map65=map65)
        expected={
            '/Application/NAVI/GDdNavi.exe':('7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485','d0abcebbf43335f65605aca13dd324875604b9ed25cb09adf97110239d2d1c1d'),
            '/Application/Av/GDdmedia.exe':('965bab6a208f0d9fab95b851d6ff4deb9686c60399e02c8df01d2abd0911533e','08c9be14a7a26f2a6dabecce99b50ad5e03da1688282032c17b6d90568fc804b'),
            '/Application/BT/btHAbigP.exe':('a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4','6cefc8618bfda95ea741c2f42f7c54220fb5583da290f6c7130ffebf82daed75')}
        if panel55:
            name=media17_lab.NAVI_EXE
            expected[name]=(expected[name][0],'3bbf358811ea51f6bb9fe619c5dc7a283c1861f384b8098425dfaafc52ae1a4d')
        if native55:
            expected[name]=(expected[name][0],'02493ae8475a1a5770cff241709bedeecb43c7e3acc72880fe97a40136ca012f')
        if offline_mode=="--home56" or audio50 in ("retire56","focus57"):
            expected[name]=(expected[name][0],'b48f1509b61d3f57b64af472ca8f0eac427d24720c687263bedf03d1db28c5aa')
        if offline_mode=="--home58":
            expected[name]=(expected[name][0],'31a643f4892087559bc354656290c209479c32939772984c5f50c9a2f9e10439')
        if offline_mode in ("--home61","--home62"):
            bt='/Application/BT/btHAbigP.exe'
            expected[bt]=(expected[bt][0],'9531484b11d4b3a12cef3a4bea7b154397e6dd362949763d4318b590f790b24b')
            expected[name]=(expected[name][0],'e68aba0fc2c9d80ec1cc95c304312c9cc1ebc340784fd49ece110f0dc6d2455c')
            if offline_mode=="--home62":
                expected[name]=(expected[name][0],'9262f26a1e1010c04cd0efae627dbdc1e11912143a4c23c48a77387cc1934e31')
        if integrated:
            if map65==21:
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'c3d061125934699b45bf4811e22dee65eec7ba22192491ec0cd625900579982c')
            if map65 in (20,22,23,24,25,26,28,29):
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'12e5d7f26f74b8b4710de916ff08e863e0435bac88a49e2a61fabb3ef5b403f9')
            if map65 in (31,32):
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'1fefc76b7bcc401468b06f129daa0c16f7c1d3e51dee48cacdf8f5df37302244')
            if map65 in (35,36,37,38,39,40,41,42,43,44):
                expected[bt]=(expected[bt][0],'d154dc50d506e6ecbdef039a07a1ef77f1aa0a8ae57ecd90a034662da85a1202')
            if map65 in (34,35,36,37):
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'41b62f85e66bf3d20ab29ba7b95e902a4099414f5ecd8a2cf98df1ede2a26e8c')
            if map65 in (38,39,40,41,42,43,44):
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'3401f40158a9af2e9b9091646a721104e477cd5bf20f806a859fdb95e81a8097')
            if map65==33:
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'90d214db52a255a752b38b8cc11077b76d2e82b38dfe840a75dd98d45c3c0284')
            if map65==30:
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'2b3e9dcf6777dfd1837d4b036a4cd3ccc3c6a81ea972985f602c25fe45e07f54')
            if map65==27:
                av=media17_lab.AV_EXE
                expected[av]=(expected[av][0],'0f99eb0f50aa05fed5391a683e50ae8e74e74e11304b2e194186cb83b2be2cd3')
            expected[name]=(expected[name][0],
                "fd13525894f2c6260b76c6472f2b0a1a2fed0398cfc76c06931364fd5866cd61" if map65==44 else
                "80d8af72dcce655a6433236ddee4c2a38664992e8c8b2a8b86c11d1dd5c019f6" if map65==43 else
                "f19c7f9e26878cf53098cd0b04a1b6e5106f4b6b8cb2beaa0ebff907aa00d5d3" if map65==42 else
                "ec88faccf8e8df2109251bcdb5364f888ef8e868ae3a3943c0ee7632dee96f47" if map65==41 else
                "38c49fda67e62e504aff1b52318dfec769b810b7979aa67cf15f0d06f1cdc4ff" if map65==40 else
                "970d34cf6d5e3e54f3b02a484128122975c1fc8613241ac4a1343a971bdf28ab" if map65==39 else
                "003c7171b8a6ec49a5bb80a703b33b29e21b8fd730511320971ed19a66a9b36a" if map65 in (37,38) else
                "3d714a62177638e6be106fd645405b17a573645a6df127b0f035a30b5248afa9" if map65==36 else
                "c4afcc89429b12542e18a15479f0860d507c6aefeeb4662be7de2254048089dc" if map65 in (31,33,34,35) else
                "75ba9ec7daa4833d1d298c57d0975d4ec4be97be685a355e9fe61b2fd7142c6b" if map65==32 else
                "c8ed00a1428492ad39eb484a4ac898901c8e08ec1d2902a91429a35413b57a21" if map65==30 else
                "afc6afb29514cee9c9a2ff63fbe2ddee5e37d27f88d3dc99b328642829e78093" if map65==29 else
                "b1c9c38e5de68e0c131dbfca4a404b58f74af398ea791bc3468230960659989f" if map65==28 else
                "2ddceeecccb60be50dc5edf77de7bde0498a5568a960f8aa156dbc046b4c9d8f" if map65==26 else
                "8159335120016cd1ec82a83eac9c5e7a498ebea1b176b9cc385e7201d78c8c8a" if map65 in (25,27) else
                "cbce405d54be96ecd3864ad651dfc59e885cb12fce4dbc630f57a71292f76e0d" if map65==24 else
                "18a94017af731b0b2062565bdc9c364f5859ac9261b4335887fa13997afaec4b" if map65==23 else
                "afc0ce0d4029939907f4d616229d15767f90086ab398284c89ac56e9c850d8fd" if map65==22 else
                "9eff261133eddbc0cf23ae4d1cd9b087c8106f8e36d207f0b5c436cdfff51527" if map65 in (19,20,21) else
                "d2bc61ca4b998a2e2b2c37d0fdbe9051ca1eac7b9bcc2ccc6679a060a6fbab60" if map65==18 else
                "35eb5ec85c6b1687c4ce9d45fa2f08a0de3ff365ad7d1ca35bdfc5e14e0de42f" if map65==17 else
                "a0f8108f3e9eff22742eae986bef34a776747b17b1d425bb6a727a1a599c9587" if map65==16 else
                "18c235f4e748084a13b093e11a7fb5b0e99171f62b87249173a032d2ae1d68f3" if map65==15 else
                "d9bcb7f811fac93bfad055fd2d41bbd0c3828756d16c558b7417a364ad6c49fc" if map65==14 else
                "a6468e7faa218218889e57d7b252dc3fb09b8e6dd6e927a4a1e5895a24cb1d10" if map65==13 else
                "7091b4e8c0ccee491d60cf73a48b97e423b88b09534c80a49e7a992cb5772e99" if map65==12 else
                "c020c775df8544f5550d4fa10021d29bcb0f0675e41674de5ef344401f196286" if map65==11 else
                "286fa5fc2e5ffc3e4f7d367d3d9744349a7e6d30aa07569d6afa9c6cc7278054" if map65==10 else
                "75da9c455e3ea2eb655c235eeadc9ce399c6fe9a97f5584406d44f5d04f71463" if map65==9 else
                "29a2a1381e89e4009e54fbdaa461d58598ef376a62fb106f4ac5929dbbc902e7" if map65==8 else
                "db53d0432e20cb622ad50db757f3d43a87d6766a653db2b5f3c2f3e75d966135" if map65==7 else
                "38fb5316d29629af34d5c93b542c0aef7022bb9f5dc03461cd4b12a1740c1d30" if map65==6 else
                "18c067152574fc9eb760477f38c0844b2b0984ecbd747a8829b1cfe698bc2453" if map65==5 else
                "74fb85965951a5dd952610d497182e74ec10ea79220f340715a1004a471166b4" if map65==4 else
                "9e25c14981ee3bea3d6c36a240da6d3d2833f357b5d234b1035a3de60196ba3f" if map65==3 else
                "b5341ec998c90e5cb43a57af5a57f35e4f3573bbbb242547f1482c57a4e6c22b" if map65==2 else
                "fe208ffb401e417fe9e24223f4784e84963a6990facea0ce380d9d8ca020f347" if map65 else
                "d4bd25dbfa644fd8965e3428275c93ff4c6829cf5f88b5c607699fa974f25817"
                if sys.argv[1:2]==["--backup64"] else
                "f1b5cafebbcec1952426322c1d1cb8d3c53742eafcd2975b8c2422152ca3ead8")
        if offline_mode=="--home60":
            expected[name]=(expected[name][0],'dd7abe882de09ef192499cbfc0e8a604ec0122b8f08e6d348418e54f8c04db73')
        if offline_mode=="--home59":
            expected[name]=(expected[name][0],'29fc632c2116be959290fea7419bda4581808c5ce953fe23c5d21551e4ef29a0')
        assert app55.keys()==expected.keys()
        for name,blob in app55.items():
            assert sha256(blob).hexdigest()==expected[name][1]
    return app55,expected


def main(controls=None, *, audio50=None, offline55=None, map65=False):
    if sys.argv[1:2]==["--menu80"]:
        if map65 not in (22,37,38,39,42,43,44) or not offline55 or controls is not None or audio50!='claim56':
            raise ValueError('isolated OEM My Menu only')
    elif sys.argv[1:2]==["--preview66"]:
        if map65 not in (3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,42,43,44) or not offline55 or controls is not None:
            raise ValueError("offline chime preview only")
    elif map65 in (4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44):
        raise ValueError("score requires isolated preview")
    elif map65 and (not offline55 or sys.argv[1:2]!=["--backup64"]):
        raise ValueError("map65 requires offline backup64")
    panel55=audio50 in ('resume55','claim56','retire56','focus57')
    offline_mode=None
    if offline55 is not None:
        allowed={'--menu80':'claim56','--preview66':'claim56','--ce55':'trace55','--panel55':'resume55','--media55':'resume55','--native55':'resume55','--early-native56':'resume55','--home56':'claim56','--home58':'claim56','--home59':'claim56','--home60':'claim56','--home61':'claim56','--home62':'claim56','--map63':'claim56','--home63':'claim56','--backup64':'claim56','--backup63':'claim56','--backup61':'claim56','--direct59':'claim56','--prev59':'claim56'}
        if (controls is not None or len(sys.argv)!=3 or sys.argv[2]!=offline55 or
                sys.argv[1] not in allowed or allowed[sys.argv[1]]!=audio50 or
                not offline55.isascii() or not offline55.isalnum()):
            raise ValueError('isolated CE run only')
        offline_mode={'--menu80':'--home63','--preview66':'--home63','--map63':'--home63','--backup64':'--home63','--backup63':'--home63','--backup61':'--home61','--direct59':'--home58','--prev59':'--home56'}.get(sys.argv[1],sys.argv[1])
    native55=audio50 in ('claim56','retire56','focus57') or offline_mode in ('--native55','--early-native56')
    media55=(map65 in (13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,42,43,44) and sys.argv[1]!='--menu80') or offline_mode=='--media55' or sys.argv[1] in ('--backup61','--backup63','--backup64')
    preflight=sys.argv[1:] in (['--preflight','--dev48'],['--preflight','--dev49'])
    if audio50:
        import oasis50_audio as experiment
        if offline55 is None and sys.argv[1:] not in (['--samsung',audio50],['--preflight',audio50]):
            raise ValueError('explicit audio50 test only')
        preflight=sys.argv[1]=='--preflight'
        root,driver,codec,pins=experiment.selection(audio50,lab.WORK/'astra50',selection(['--samsung','--dev49']))
    else:
        root,driver,codec,pins=selection(['--samsung',sys.argv[2]] if preflight else sys.argv[1:])
    if not __debug__ or lab.disk_usage(lab.WORK).free < 10*1024**3:
        raise ValueError('explicit PC Samsung test only')
    # Keep the validated images in memory so a replacement on disk between
    # validation and staging can never substitute a different decoder.
    emitted=(driver,codec)+tuple(p for p in pins if p.name=='i30lc50.dll')
    if audio50 in ('owner54','trace55','resume55','claim56','retire56','focus57'):
        emitted+= (driver.with_name('i30nav.dll'),)
    binaries={p:p.read_bytes() for p in emitted}
    assert all(sha256(data).hexdigest()==pins[p] for p,data in binaries.items())
    app55,expected = home_images(audio50,offline_mode,panel55,native55,map65=map65)
    monitor = None
    if audio50:
        observer=experiment.AudioMonitor
        if audio50 in ('join','pace','cadence') and os.environ.get('OASIS_PROFILE51')=='1':
            from oasis51_profile import Phases
            observer=Phases
        monitor=observer(binaries[driver])
    elif len(sys.argv)==3:
        import pefile
        from oasis49_observe import Monitor, CLOCK_LR, CLOCK, DISPATCH
        monitor=Monitor(sys.argv[2])
        with pefile.PE(data=binaries[driver],fast_load=True) as pe:
            assert pe.get_data(CLOCK_LR-8,len(CLOCK))==CLOCK
            assert pe.get_data(monitor.sites[0]-16,len(DISPATCH))==DISPATCH
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND = 4500000
    journals = installed(a009=True,service=True)
    assert all(lab.file_hash(path)==pin for path,pin in pins.items())
    os.environ['GD13MY_CLOCK_DLL'] = str(lab.CLOCK)
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    with (lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,
          lab.STOCK.open('rb') as a,TemporaryDirectory(dir=root) as t):
        image = v.AppPartitionOverlay(m,a)
        first = lab.DISK_START_LBA
        card = v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        sectors = seed(image,journals,offline55 is None,True,a009=True,service=True)
        image.seek(0)
        lba = lab.disk_partition_ranges(image.read(512))[0]['lba']
        volume=Partition(image,lba,sectors,True)
        with PyFatBytesIOFS(volume) as fs:
            if offline_mode in ('--home58','--home59','--home60','--home61','--home62','--home63'):
                if map65 in (4,5,6,7,8,9,10,11,12): import oasis67_ui as overlay
                elif offline_mode=='--home63': import oasis63_ui as overlay
                elif offline_mode=='--home62': import oasis62_av as overlay
                else: import oasis58_av as overlay
                layout58=overlay.overlay(fs,volume)
            for name,blob in app55.items():
                assert sha256(fs.readbytes(name)).hexdigest()==expected[name][0]
                fs.remove(name)
                fs.writebytes(name,blob)
            fs.remove("/Application/NAVI/"+driver.name)  # replace only in the volatile FAT map
            if audio50 in ('owner54','trace55','resume55','claim56','retire56','focus57'):
                nav='/Application/NAVI/i30nav.dll'
                assert sha256(fs.readbytes(nav)).hexdigest()=='ccd0388ca0af2c7a61b0027830f5a5cca4364047514fe2d0e223529764cac216'
                fs.remove(nav)
            assert not any(fs.exists('/Application/NAVI/'+p.name) for p in emitted[1:])
            for p in emitted:
                fs.writebytes('/Application/NAVI/'+p.name,binaries[p])
        with PyFatBytesIOFS(Partition(image,lba,sectors)) as fs:
            if offline_mode in ('--home58','--home59','--home60','--home61','--home62','--home63'):
                overlay.verify(fs,layout58)
            for name,blob in app55.items():
                assert fs.readbytes(name)==blob
            if app55: print('home55 verified',len(app55),fs.getsize('/Application/NAVI/i30usb.dll'),flush=True)
            for p in emitted:
                assert fs.readbytes('/Application/NAVI/'+p.name)==binaries[p]
        card.initial_sectors = sectors
        print('volatile candidate verified',flush=True)
        if preflight:
            print('preflight only, no phone or guest started',flush=True)
            return
        if offline55 is not None:
            from oasis54_home import run_card
            early56=offline_mode=='--early-native56'
            direct=sys.argv[1] in ('--direct59','--prev59')
            output=lab.WORK/('astra62' if offline_mode in ('--home62','--home63') else 'astra61' if offline_mode=='--home61' else 'astra60' if offline_mode=='--home60' else 'astra59' if direct or offline_mode=='--home59' else 'astra58' if offline_mode=='--home58' else 'astra56' if early56 or offline_mode=='--home56' else 'astra55')/offline55
            output.mkdir(exist_ok=False)
            if media55:
                from oasis55_media import exercise
                return exercise(card,output,Path(t),run_card, enhanced=offline_mode in ('--home61','--home63'), footer=offline_mode=='--home63')
            return run_card(card,output,early=early56,observe59=direct,direct59=direct)
        phone = Samsung()
        try:
            metrics = Bulk(phone)
            if audio50:monitor.watch(phone)
            machine = Trial(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),
                Path(t)/'live',phone_port=phone,auto_calibrate=True,display_mode=2,usb_clock_units=64000000,
                virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,dmb_connected=False,
                assist_navi_start=True,assist_touch_calibration=True)
            machine.metrics = metrics
            machine.integrated55=bool(app55)
            machine.reasons55=set()
            machine.start_wall = monotonic()
            machine.capture_ddraw = False
            if monitor:monitor.clock = machine.clock_ticks
            machine.monitor = monitor
            install_test_filetime(machine, guest_hz=v.GUEST_TICKS_PER_SECOND,
                                  observer=machine.observe if monitor else None)
            machine.stock_renderer = v.GuestGL(machine,lab.NAV)
            try:
                if monitor:
                    from oasis49_observe import attach_playback
                    attach_playback(machine, v.GUEST_TICKS_PER_SECOND)
                machine.trial_operator = controls
                machine.idle_controls54 = audio50 in ("compact54","owner54","trace55","resume55","claim56","retire56","focus57")
                result = machine.run_window(1800 if controls else 540)
                print(result['stop'])
                if audio50 and result['stop']=='guest_error':
                    # No serial trace, register arguments, stacks or payload bytes.
                    print('pc,lr,count',result['pc'],result['stop_context']['lr'],result['exception_count'])
                    for event in result['exceptions'][-3:]:
                        print({k:event[k] for k in ('kind','number','opcode','pc','lr','access','address','fault_status',
                                                    'delivery_stopped','instruction_pa') if k in event})
                    raise RuntimeError('guest stopped during PC audio test')
            finally:
                machine.stock_renderer.close()
                machine.report_media()
                if audio50:monitor.finish()
                u = machine.uart.output
                print('final',AUTH in u,v.FIRST_FRAME in u,v.MANUAL_DESTROYED in u,v.LISTENER_STOPPED in u)
        finally:
            phone.shutdown()


if __name__ == '__main__':
    main()
