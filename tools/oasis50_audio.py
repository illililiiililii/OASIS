"""Passive USB framing and authenticated projection counters for PC overlays only."""
from collections import Counter, deque
from time import monotonic_ns
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from oasis49_observe import Monitor, CLOCK

R13_CLOCK=bytes.fromhex('0c008de886f5ffeb4c308fe20c0093e8')
R12_CLOCK=bytes.fromhex('0c008de8a0f5ffeb4c308fe20c0093e8')
# Validate the region containing all three measurement sites. The complete
# deployment image is pinned by check_a011_pair, not by the PC observer.
R12_MONITOR_RANGES=(
    '2804eb4b84cb03378ed47ce847b2f16d2b0ee610ed6e6f665a2aca5bde576976',  # package
    '2fa7215995b41365356b103419675d227756d1cbe9383400b784a63894da579a',  # isolated peer
)
MARK = bytes.fromhex('0cc0a0e10aa0a0e10bb0a0e11eff2fe1')
PINS = {
    'focus57':'e420a975859f7abc62eab6d98faea90b889f7d2c57dc80ebd3ec408039f78cd4',
    'retire56':'b344ddd67e62dde5f411b59c3de670b427fb7243808944ae1d445b2db18354af',
    'claim56':'a2664e87022e9e9b54ecc1c3fc069c906b2b8bb64bfedb24c42acd8b6376e2c6',
    'resume55':'532b3ff9c2bad751c246a2b3cc2c97b37ef516bb96c903da4ec613d8283ed191',
    'trace55':'532b3ff9c2bad751c246a2b3cc2c97b37ef516bb96c903da4ec613d8283ed191',
    'owner54':'fe7cb6892c2328ac3778912ebc90afa27eee0e56908aac554ad06744b77e8647',
    'compact54':'9b08e40a8b2dc151565f16d4aa5ae946c7399757bbf97d3223e2ea38c52d09de',
    'recover51':'cc23a6c0f20b8ce33af8addb2697a9e574e0c3a173c1dfbb3125c0d2d40970c2',
    'yield51':'9478fdb4dd7ef5b981db731e8bd7ff3f1ea52158819e2706c640c684d2c54e92',
    'cadence':'5674c848b0d0a6512543d904372104a6c31dcaa61ac8a4fc7336e7f93316c798',
    'pace':'08d3265b6cb9b7181bb09c610b36d5f73d70c5bd43dbe1650f9188999790dafc',
    'join':'04b256a821bf02f1e75c02dccb406a276405de2c8cfdf6a8f299bb269beec729',
    'lc':'03c729a508527867fbfd06b1e0e5a5196baa4e10ad236d3b8ad357733b69de1e',
    'raw':'c1045df376fae8b6c36d05eee92e518e80899d9dad921c47de052494ae3ad021',
    'adts':'3618fd3ec45ae3ec4169f2710b31954fd6ab8643f202688cc1c3aaaa2f13c4da',
    'bt':'5f710f0e5e08e9545e033d06c3d48f3b62ef00f402a8a4a11cca207a65a64160',
    'null':'577c7cc70088e7e1951d58779a46dda84e8f099394435670cba2d0bfc5a0c0e4',
}


def selection(name, root, base):
    _, _, codec, pins = base
    driver = root / ('probe-audio50-'+name+'-dev49-worker/i30usb.dll')
    if name in ('pace','cadence','yield51','recover51'):
        driver=root.parent/'astra51'/driver.parent.name/driver.name
    if name in ('compact54','owner54'):
        driver=root.parent/'astra54'/('trial-audio50-'+name+'-dev49-worker')/driver.name
        if name=='owner54':
            pins={**pins,driver.with_name('i30nav.dll'):'470bce46e346ae893f1a68c4fd60505171bd817220bd24cd42ee274162f50ace'}
    if name=='focus57':
        driver=root.parent/'astra57/focusC/trial-audio50-focus57-dev49-worker/i30usb.dll'
        pins={**pins,driver.with_name('i30nav.dll'):'bc8b312877ff46275d25e0b35537f496760d8a64ee8006d8d00c883eb4431a06'}
    if name in ('claim56','retire56'):
        driver=root.parent/'astra56'/('pc' if name=='claim56' else 'pc2')/('trial-audio50-'+name+'-dev49-worker/i30usb.dll')
        pins={**pins,driver.with_name('i30nav.dll'):'bc8b312877ff46275d25e0b35537f496760d8a64ee8006d8d00c883eb4431a06'}
    if name=='resume55':
        driver=root.parent/'astra55/trial-audio50-resume55-dev49-worker/i30usb.dll'
        pins={**pins,driver.with_name('i30nav.dll'):'4b5d6fa22c7351749b8b68b4b2dcb5be829be8db2251551a71830be889cee32d'}
    if name=='trace55':
        driver=root.parent/'astra55/trial-audio50-trace55-dev49-worker/i30usb.dll'
        pins={**pins,driver.with_name('i30nav.dll'):'80b33cb4dea69d5a09882225031f88dc2d334c694b29f6d4337c213a754fa779'}
    if name in ('join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56','focus57'):
        pins={**pins,root/'prepared/i30lc50.dll':'a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'}
    if name=='lc':
        pins={**pins,root/'i30lc50.dll':'01284e5b90be46906f40371dbc546ebefa67b59a030ba54d76e7b168fdaac5c1'}
    return root, driver, codec, {**{p:v for p,v in pins.items() if p.name!='i30usb.dll'},driver:PINS[name]}


class Wire:
    """Count only public transport headers. Skip all body bytes, never resync by scanning."""
    def __init__(self):
        self.header = bytearray()
        self.left = self.total = 0
        self.failed = False
        self.counts = Counter()
        self.fragments = Counter()
        self.header_observer = None
        self.open_channels = set()
        self.read_calls = self.full512 = self.large_reads = 0

    def feed(self, data):
        if self.failed:
            return
        data = memoryview(data).cast('B')
        self.read_calls += 1
        self.full512 += len(data)==512
        self.large_reads += len(data)>512
        while data:
            if not self.left:
                take = min(4-len(self.header),len(data))
                self.header.extend(data[:take])
                data = data[take:]
                if len(self.header)<4:
                    break
                ch, flags, hi, lo = self.header
                self.header.clear()
                self.left = hi*256+lo
                if not self.left or flags & 0xf0:
                    self.failed = True
                    return
                if flags & 3 == 1:
                    self.left += 4
                self.ch = ch if ch in (0,1,2,3,4,5,6) else 99
                self.end = flags & 10 == 10
                if self.header_observer is not None:
                    self.header_observer(self.ch,flags)
                if flags & 8:
                    self.fragments[self.ch] += 1
                    self.open_channels.add(self.ch)
            take = min(self.left,len(data))
            data = data[take:]
            self.total += take
            self.left -= take
            if not self.left and self.end:
                self.counts[self.ch]+=1
                self.open_channels.discard(self.ch)


def check_drained_trial(pe, mapped):
    # Isolated R12 comparison only. Require the complete ARM text, as
    # well as both passive monitor sites and the original UTC bounds.
    from check89_clockarm import compare_site
    if (pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
            pe.OPTIONAL_HEADER.SizeOfImage!=274432 or pe.get_overlay() or
            [s.SizeOfRawData for s in pe.sections]!=[210432,39936,512,512,512,2048] or
            R12_CLOCK not in mapped or pe.sections[0].VirtualAddress!=0x1000 or
            sha256(mapped[0x1000:0x5600]).hexdigest()!='9f2b495840462ff89cae6a3fa4f4226272e0b253b3ad89adc2bc27fb7828e83d' or
            sha256(pe.sections[0].get_data()).hexdigest()!='43ba2b642cfc768e1c5540652519768a87608c0fb1e9e4d743881e3c81560eec' or
            compare_site(pe,worker194=True,r12=True)[0]!=0x554c):
        raise ValueError('unexpected drained trial')


def check_full_mix_trial(pe, mapped):
    # Only the isolated stereo block comparison may use this observer.
    from check89_clockarm import compare_site
    if (pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
            pe.OPTIONAL_HEADER.SizeOfImage!=274432 or pe.get_overlay() or
            [s.SizeOfRawData for s in pe.sections]!=[210432,39936,512,512,512,2048] or
            R12_CLOCK not in mapped or pe.sections[0].VirtualAddress!=0x1000 or
            sha256(mapped[0x1000:0x5600]).hexdigest()!='5df54bf943f1a371b8cf3c58fc7e36beafbafabdb05470a0ff3a25e4629c475f' or
            sha256(pe.sections[0].get_data()).hexdigest()!='f3854c879fb669c05ee7f8d6229d74f637a399536457cffb4a4815720f6373b1' or
            compare_site(pe,worker194=True,r12=True)[0]!=0x554c):
        raise ValueError('unexpected full mix trial')


ATTACH_CLOCK=bytes.fromhex('0c008de824f5ffeb4c308fe20c0093e8')


OWNED_CLOCK=bytes.fromhex('0c008de810f5ffeb4c308fe20c0093e8')


def check_owned_lab(pe,mapped):
    from check89_clockarm import compare_site
    if (not __debug__ or pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
            pe.OPTIONAL_HEADER.SizeOfImage!=274432 or pe.get_overlay() or
            pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size or
            [s.SizeOfRawData for s in pe.sections]!=[210432,39936,512,512,512,2048] or
            pe.sections[0].VirtualAddress!=0x1000 or
            mapped.count(OWNED_CLOCK)!=1 or mapped.index(OWNED_CLOCK)!=0x3c84 or
            mapped.count(MARK)!=1 or mapped.index(MARK)!=0x530c or
            sha256(mapped[0x1000:0x5900]).hexdigest()!='318b2f1d7f4bb5a403b378eb3c8cdeb462095a6be52fe45b6e8ce1b6adf5cd9d' or
            sha256(pe.sections[0].get_data()).hexdigest()!='c1baf48596f1a7c5b9c063115573e9a30301f360a011b3f416ca66b061c01c95' or
            compare_site(pe,worker194=True,r13=True,owned=True)[0]!=0x578c):
        raise ValueError('unexpected R14 laboratory receiver')


def check_attach_lab(pe,mapped):
    from check89_clockarm import compare_site
    if (not __debug__ or pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
            pe.OPTIONAL_HEADER.SizeOfImage!=274432 or pe.get_overlay() or
            pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size or
            [s.SizeOfRawData for s in pe.sections]!=[210432,39936,512,512,512,2048] or
            pe.sections[0].VirtualAddress!=0x1000 or
            mapped.count(ATTACH_CLOCK)!=1 or mapped.index(ATTACH_CLOCK)!=0x3c34 or
            mapped.count(MARK)!=1 or mapped.index(MARK)!=0x52bc or
            sha256(mapped[0x1000:0x5800]).hexdigest()!='82d3b8ddefb1c6e7b8fa7caca029ab9a2327e6620b597231a723424047f9d365' or
            sha256(pe.sections[0].get_data()).hexdigest()!='df9524022c0faff23f1098d02f4173bdbe1e8cb9ce17c672198c8430b7f1623a' or
            compare_site(pe,worker194=True,r13=True,attach=True)[0]!=0x573c):
        raise ValueError('unexpected attach laboratory receiver')


def check_r13_lab(pe,mapped):
    from check89_clockarm import compare_site
    if (not __debug__ or pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
            pe.OPTIONAL_HEADER.SizeOfImage!=274432 or pe.get_overlay() or
            pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size or
            [s.SizeOfRawData for s in pe.sections]!=[210432,39936,512,512,512,2048] or
            pe.sections[0].VirtualAddress!=0x1000 or
            mapped.count(R13_CLOCK)!=1 or mapped.index(R13_CLOCK)!=0x3aac or
            mapped.count(MARK)!=1 or mapped.index(MARK)!=0x5134 or
            sha256(mapped[0x1000:0x5600]).hexdigest()!='5fe3b8be413138db1998e1e128a9dd2f43e978562fef82135a20f8993f00493d' or
            sha256(pe.sections[0].get_data()).hexdigest()!='73c99cae0bf548e64785616d70cd8bc7525fe0b73fd47291101dedf4054d45e5' or
            compare_site(pe,worker194=True,r13=True)[0]!=0x55b4):
        raise ValueError('unexpected R13 laboratory receiver')


class AudioMonitor(Monitor):
    def __init__(self, image, *, drained_trial=False, full_mix_trial=False, r13_lab=False, attach_lab=False, owned_lab=False):
        super().__init__('--dev49')
        import pefile
        if sum(map(bool,(full_mix_trial,drained_trial,r13_lab,attach_lab,owned_lab)))>1:
            raise ValueError('conflicting monitor trials')
        with pefile.PE(data=image,fast_load=not (drained_trial or full_mix_trial or r13_lab or attach_lab or owned_lab)) as pe:
            mapped = pe.get_memory_mapped_image()
            if owned_lab:
                check_owned_lab(pe,mapped)
            elif OWNED_CLOCK in mapped:
                raise ValueError('select the R14 observer')
            elif attach_lab:
                check_attach_lab(pe,mapped)
            elif ATTACH_CLOCK in mapped:
                raise ValueError('select the isolated attach observer')
            elif r13_lab:
                check_r13_lab(pe,mapped)
            elif R13_CLOCK in mapped:
                raise ValueError('select the isolated R13 observer')
            elif full_mix_trial:
                check_full_mix_trial(pe,mapped)
            elif drained_trial:
                check_drained_trial(pe,mapped)
            elif R12_CLOCK in mapped and (not pe.sections or
                    pe.sections[0].VirtualAddress!=0x1000 or
                    sha256(mapped[0x1000:0x5600]).hexdigest() not in R12_MONITOR_RANGES):
                raise ValueError('unexpected R12 monitor code')
        # Synthetic peers enroll a fresh CA, changing the image digest.
        # Live drivers are independently pinned in the launcher.
        clocks=[x for x in (CLOCK,R12_CLOCK,R13_CLOCK,ATTACH_CLOCK,OWNED_CLOCK,bytes.fromhex('0c008de8b8f3ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de8b4f3ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de864f3ffeb4c308fe20c0093e8'),  # PC poll86, BL 0x10e0
                            bytes.fromhex('0c008de8fcf2ffeb4c308fe20c0093e8'),  # PC fence87, BL 0x10e0
                            bytes.fromhex('0c008de812f3ffeb4c308fe20c0093e8'),  # PC setup86, BL 0x10e0
                            bytes.fromhex('0c008de8d6f3ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de8dcf3ffeb4c308fe20c0093e8'),bytes.fromhex('0c008de80af4ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de884f4ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de8f0f4ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de850f5ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de8a6f5ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de870f5ffeb4c308fe20c0093e8'),
                            bytes.fromhex('0c008de852f5ffeb4c308fe20c0093e8')) if x in mapped]
        if len(clocks)!=1:
            raise ValueError('unknown clock anchor')
        self.clock_code=clocks[0]
        if mapped.count(MARK)!=1 or mapped.count(self.clock_code)!=1:
            raise ValueError('unreviewed monitor anchors')
        self.marker = mapped.index(MARK)
        self.lr = mapped.index(self.clock_code)+8
        if self.clock_code==R12_CLOCK and (self.lr,self.marker)!=(0x3a4c,0x50cc):
            raise ValueError('unexpected R12 monitor sites')
        self.wire = Wire()
        self.start = monotonic_ns()
        self.lines = deque(maxlen=4096)
        self.startup = []

    def watch(self, port):
        invoke = port.backend.invoke
        def sample(fn,*args,**kwargs):
            result = invoke(fn,*args,**kwargs)
            if getattr(fn,'__name__','')=='read' and not self.wire.failed:
                try:
                    self.wire.feed(result)
                except (TypeError, ValueError, BufferError):
                    self.wire.failed=True
            return result
        port.backend.invoke=sample

    def install(self,cpu,lr,read):
        base=lr-self.lr
        if self.bound or base<0 or base & 4095:
            return
        pc=base+self.marker
        if read(lr-8,len(self.clock_code))!=self.clock_code or read(pc,len(MARK))!=MARK:
            return
        cpu.hook_add(UC_HOOK_CODE,self.observe,begin=pc,end=pc)
        # The USB wait path can hit the marker before the clock anchor.
        # Unicorn doesn't instrument already translated code on hook_add.
        if hasattr(self,'stages64'):
            cpu.ctl_remove_cache(pc,pc+len(MARK))
        self.bound=True

    def observe(self,cpu,pc,size,unused):
        self.note(*(cpu.reg_read(reg) for reg in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)))

    def note(self,kind,ch,code,n):
        stats=self.stats
        if kind==1:
            self.record(ch,code,n)
            stats['rx_ch'+str(ch)]+=1
            if ch==4 and code in (7,0x8000,0x8001,1):
                stats[{7:'music_open',0x8000:'music_setup',0x8001:'music_start',1:'music_config'}[code]]+=1
        elif kind in (2,3):
            if code==0x8004 and ch in (3,4,6):
                stats[{3:'video',4:'music',6:'guide'}[ch]+('_ack_sent' if kind==2 else '_ack_failed')]+=1
            if kind==2 and ch==0 and code==19 and n==3:
                stats['focus_loss_reply']+=1
        elif kind==4 and ch==4 and code==0x8000:
            stats['music_requested_codec']=n
        elif kind==5:
            stats['advertised']=ch
            stats['sdp_length']=n
        elif kind==6:
            stats['null_blocks' if code==0 else 'null_errors']+=1
            return
        elif kind==8:
            if code==65535:
                stats['aac_asc']+=1
            elif code:
                stats['adts_frames']+=code
                stats['adts_bytes']+=n
            else:
                stats['unframed']+=1
        elif kind==9:
            stats['lc_open' if code else 'lc_open_failed']+=1
        elif kind==10:
            stats['lc_unload' if code else 'lc_residual']=n
        elif kind==11:
            stats['lc_frames' if code==4096 else 'lc_error']+=1
            stats['lc_ms']+=n
            stats['lc_max_ms']=max(stats['lc_max_ms'],n)
        elif kind==12:
            stats['lc_heap']=max(stats['lc_heap'],n)
            return
        elif kind==23:
            stats['late_submitted' if code else 'late_refused']+=1
        elif kind==21:
            stats['wave_busy_timeout']+=1
            stats['last_inqueue_mask']=code
            stats['last_deadline_overrun_ms']=n
            print('busy58',code,n,self.clock(),flush=True)
        elif kind==22:
            stats['mixer_error']+=1
            print('mix58',code,n,self.clock(),flush=True)
        elif kind==20:
            stats['lc_restart_adts']+=1
        elif kind==19:
            stats[{3:'full_loss',5:'temporary_loss',6:'restored_focus'}[code]]+=1
            print('focus57',code,self.clock(),flush=True)
        elif kind==18:
            stats['lc_late_retired']+=1
        elif kind==17:
            stats[{1:'exit_touch_poll',2:'exit_service'}[code]]+=1
            print('exit55 transport',code,self.clock(),flush=True)
        elif kind==16:
            if len(self.startup)<12:
                self.startup.append((ch,code,n,self.clock(),stats['wave_nonzero'],stats['music_ack_sent']))
        elif kind==15:
            stats['isolated_loss']+=1
        elif kind==14:
            stats['lc_congestion_loss']+=1
        elif kind==13:
            stats['lc_rejoin']+=1
        elif kind==7:
            stats[{2:'touch_down',3:'touch_up',4:'touch_move'}.get(code,'other_touch')]+=1
        if kind==1 and code==0 and ch==4 and stats['music_data']%32 not in (0,1):
            return
        if kind==2 and code==0x8004 and ch==4 and stats['music_ack_sent']%32 not in (0,1):
            return
        self.lines.append([(monotonic_ns()-self.start)//1000000,self.clock(),kind,ch,code,n,
                           self.wire.counts[3],self.wire.counts[4],stats['video_data'],stats['music_data']])

    def report(self):
        result=super().report()
        result['headers']=(dict(self.wire.counts),self.wire.failed)
        return result

    def finish(self):
        if self.startup:
            print('startup54 au,pending,mask,tick,wave,ack',self.startup,flush=True)
        print('timeline50',list(self.lines),flush=True)
