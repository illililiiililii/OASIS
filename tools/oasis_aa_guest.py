"""PC only. Four authenticated virtual AA AUs on a temporary .061 CE overlay."""
import argparse
from copy import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from time import monotonic

import inspect_ce_pe
import verify_gd13my_virtual_phone as v
from gd13my_display import LcdDisplay, scanout_png, uyvy_layout
from oasis_guest_core import DspMixin
from verify_ce_vid1_matrix import decoder, fixture, planar_bytes

HOME = Path('D:/GD13MY-Dev-Interim')
WORK = HOME / 'Workspace'
BASE = Path('D:/gd13my-h264-neon/build')
EXPORTS = HOME / 'Tools/phase1-rom.json'
SDK = HOME / 'Repo/build/accel6-recheck'
IMAGE = WORK / 'accel10/retained-test-only.img'
DISK = BASE / 'recovery/media/gd13my-media-v2.img'
STREAM = 'bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf'


def digest(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


class Source:
    def __init__(self, units=None):
        if units is not None:
            self.units = units
            self.hashes = [sha(unit) for unit in units]
            return
        self.units, level = fixture(800, 480, 'baseline', 30, 1500)
        if level != 31 or hashlib.sha256(b''.join(self.units)).hexdigest() != STREAM:
            raise ValueError('unexpected fixture')
        self.hashes = [hashlib.sha256(unit).hexdigest() for unit in self.units]

    def encode(self, frame):
        packet = v.av.Packet(self.units[frame.pts])
        packet.is_keyframe = frame.pts == 0
        return [packet]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def references(units):
    # Host reference only. Neither the decoder nor the display here has a guest mapping.
    codec = decoder()
    display = LcdDisplay()
    expected = []
    for au in units:
        frame, = codec.decode(v.av.Packet(au))
        if frame.is_corrupt or (frame.width, frame.height) != (800, 480):
            raise ValueError('invalid reference')
        yuv = planar_bytes(frame)
        packed = bytearray(768000)
        packed[1::2] = yuv[:384000]
        # Firmware duplicates chroma rows when converting 4:2:0 to packed 4:2:2.
        for y in range(480):
            j = (y // 2) * 400
            packed[1600*y:1600*(y+1):4] = yuv[384000+j:384400+j]
            packed[1600*y+2:1600*(y+1):4] = yuv[480000+j:480400+j]
        rgb = display.convert_uyvy(bytes(packed), 800, 480, 1600, (800, 480))
        expected.append(dict(uyvy=sha(packed), rgb=sha(rgb)))
    if codec.decode(None) or len({e['rgb'] for e in expected[1:]}) != 3:
        raise ValueError('ambiguous references')
    return expected


def snapshot(machine, expected):
    ack = machine.phone_port.acks
    tick = machine.clock_ticks()
    # Capture on a copy so the viewer's scanout cache is not changed by this probe.
    display = copy(machine.display)
    report, frame = display.capture_rgb(machine.cpu.mem_read, machine.contains_ram)
    planes = []
    rgb = None
    if frame:
        w, h = report['width'], report['height']
        rgb = sha(frame[-w*h*3:])
        for number, regs in enumerate(display.uyvy, 1):
            layout = uyvy_layout(regs, w, h, machine.contains_ram)
            if layout is None:
                continue
            pa, x, y, width, height, sw, sh, pitch, span = layout
            data = machine.cpu.mem_read(pa, span)
            packed = b''.join(data[j*pitch:j*pitch+2*sw] for j in range(sh))
            planes.append(dict(vid=number, layout=layout, uyvy=sha(packed)))
    def match(key, digest):
        if 1 <= ack <= len(expected) and expected[ack-1][key] == digest:
            return ack
        return next((i for i, ref in enumerate(expected, 1) if ref[key] == digest), None)
    for plane in planes:
        plane['matches_au'] = match('uyvy', plane['uyvy'])
    exact = (ack in range(2, 5) and len(planes) == 1 and
             planes[0]['layout'][1:7] == (0, 0, 800, 480, 800, 480) and
             planes[0]['matches_au'] == ack and match('rgb', rgb) == ack)
    return dict(ack=ack, ticks=tick, lcd=report, planes=planes, rgb=rgb,
                rgb_matches_au=match('rgb', rgb), exact=exact)


class Done(Exception):
    """The four-AU diagnostic ends before the generic touch and replug test."""


class Run(DspMixin, v.NativeIntegrationRun):
    def safety_screen(self):
        return snapshot(self, self.options.expected)

    def inspect_projection(self):
        self.next_frame_time = monotonic() + 0.1

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if self.menu_offset is not None:
            if self.clock_ticks() > self.menu_limit:
                raise RuntimeError('menu did not return after teardown')
            if v.NAVIGATION_MENU_ACK not in self.uart.output[self.menu_offset:]:
                return
            if self.next_launch is None:
                self.next_launch = monotonic()+2
                return
            if monotonic() < self.next_launch:
                return
            self.menu_offset = self.next_launch = None
            if len(self.sessions) == options.repeat:
                self.closing.set()
                cpu.emu_stop()
                return
            self.replace_phone(attach=False)
            self.new_session()
            self.finish_tick = self.detached_at = None
            self.tap(*self.native_menu_touch)
            return
        if self.phone_port.acks < 4:
            return
        if self.finish_tick is None:
            self.finish_tick = self.clock_ticks() + 2 * 32768
            self.phone_port.quiescing = True
        if self.clock_ticks() < self.finish_tick:
            return
        if options.detach and self.detached_at is None:
            self.detached_at = len(self.uart.output)
            self.phone_port.controller.set_cable(False)
            self.finish_tick = self.clock_ticks()+32768
            self.release_limit = self.clock_ticks()+45*32768
            return
        if options.detach and not self.detach_finished() and self.clock_ticks() < self.release_limit:
            return
        if options.repeat > 1 and self.detach_finished():
            self.record_session()
            self.menu_offset = len(self.uart.output)
            self.menu_limit = self.clock_ticks()+60*32768
            self.micom.reply(v.NAVIGATION_MENU_PACKET)
            return
        self.closing.set()
        cpu.emu_stop()

    def run_window(self, seconds):
        self.finish_tick = self.detached_at = None
        self.menu_offset = self.next_launch = None
        self.sessions = []
        self.expect_manual_return = options.repeat > 1
        phone = self.phone_port
        phone.encoder = source = options.source
        phone.frames = len(source.units)
        expected = references(source.units)
        import psutil
        process = psutil.Process()
        observations = []
        original_ack = phone.video_ack

        def observe_ack():
            original_ack()
            row = snapshot(self, expected)
            row.update(decode_replies=len(self.options.pictures),
                       irq_reads=self.received, irq_ack=self.acknowledged)
            with process.oneshot():
                ct = process.cpu_times()
                row.update(host_wall=monotonic(), host_cpu=ct.user+ct.system,
                           host_rss=process.memory_info().rss, **v.sample_free_pages(self))
            if row['exact'] and not options.samsung_replay:
                report, rgb = copy(self.display).capture_rgb(self.cpu.mem_read, self.contains_ram)
                path = options.output / ('lcd-ack-%d.png' % row['ack'])
                path.write_bytes(scanout_png(report['width'], report['height'], rgb))
            observations.append(row)
            print('AA ACK LCD', row, flush=True)

        def record_session():
            evidence = dict(session=len(self.sessions)+1, sent=phone.sent, acks=phone.acks,
                            tls=phone.tls.ready, pictures=self.options.pictures, observations=observations,
                            **v.sample_free_pages(self))
            dsp = options.decoder == 'dsp'
            if (not phone.tls.ready or phone.sent != phone.acks or phone.acks != 4 or
                    [t['h264_sha256'] for t in phone.timing] != source.hashes or
                    len(self.options.pictures) != (4 if dsp else 0) or
                    [r['decode_replies'] for r in observations] != ([1,2,3,4] if dsp else [0]*4)):
                raise RuntimeError('incomplete replug')
            for i, ack in enumerate(observations):
                if ack['rgb_matches_au'] != i+1 or (i and not ack['exact']):
                    raise RuntimeError('incorrect LCD on replug')
                if dsp:
                    pic = self.options.pictures[i]
                    if (pic['consumed'] != pic['size'] or not pic['packed' if i else 'black']
                            or pic['irq_ack'] > ack['ticks']):
                        raise RuntimeError('incorrect frame on replug')
            self.sessions.append(evidence)
            (options.output/'cycles.json').write_text(json.dumps(self.sessions, indent=2))
            print('verified detach', len(self.sessions), flush=True)

        def new_session():
            nonlocal phone, original_ack, observations
            phone.video_ack = original_ack
            phone = self.phone_port
            phone.encoder, phone.frames = source, len(source.units)
            observations = []
            self.options.pictures = []
            original_ack = phone.video_ack
            phone.video_ack = observe_ack

        self.record_session, self.new_session = record_session, new_session
        phone.video_ack = observe_ack
        self.attach_dsp(options)
        self.options.expected = expected
        self.options.access_units = source.units
        result = {}
        try:
            result = super().run_window(seconds)
        finally:
            phone.video_ack = original_ack
            self.close_dsp()
            out = options.output
            uart = bytes(self.uart.output)
            (out/'guest.uart').write_bytes(uart)
            released = self.detached_at is not None and self.detach_finished()
            info = dict(decoder=options.decoder, private_replay=bool(options.samsung_replay),
                        display_released=released, lcd_reference=expected, at_ack=observations, final=snapshot(self, expected),
                        ticks=self.clock_ticks(), stop=result.get('stop'), tls=phone.tls.ready,
                        sent=phone.sent, acks=phone.acks, timing=phone.timing,
                        surfaces=self.options.pictures, firmware=self.options.transactions, irq26=self.irq_counts.get(26, 0),
                        acknowledged=self.acknowledged, received=self.received,
                        dsp_version=uart.count(b'ProcessVersionRsp::DSP Version major:6 minor:2 point:61'),
                        usb_sha256=digest(options.ce_build/'i30usb.dll'))
            (out/'aa.json').write_text(json.dumps(info, indent=2), encoding='utf8')
            print(info, flush=True)
            report, pixels = self.display.capture_rgb(self.cpu.mem_read, self.contains_ram)
            print('LCD', report, flush=True)
            if pixels and not options.samsung_replay:
                (out/'lcd.png').write_bytes(scanout_png(report['width'], report['height'], pixels))
            with DISK.open('rb') as disk, TemporaryDirectory(dir=out) as tmp:
                field = v.read_field_log(disk, self.card, Path(tmp))
                (out/'field-diagnostics.log').write_bytes(field)
        if options.repeat > 1 and (len(self.sessions) != options.repeat or
                self.menu_offset is not None or len(self.options.transactions) != self.acknowledged):
            raise RuntimeError('repeated detach or map recovery incomplete')
        if options.safety and self.safety_state != 'complete':
            raise RuntimeError('incomplete virtual reverse/touch test: ' + self.safety_state)
        if options.decoder != 'dsp':
            if (result.get('stop') == 'guest_error' or not phone.tls.ready or phone.acks != 4 or
                    [t['h264_sha256'] for t in phone.timing] != source.hashes or
                    any(t[0] == 0x803 for t in self.options.transactions) or
                    (b'FF10: first 800x480' in uart) != (options.decoder == 'integer') or
                    [r['rgb_matches_au'] for r in observations] != [1,2,3,4] or
                    options.detach and not released):
                raise RuntimeError('software comparison incomplete')
            raise Done
        if (result.get('stop') == 'guest_error' or not phone.tls.ready or phone.acks != 4 or
                [t['h264_sha256'] for t in phone.timing] != source.hashes or
                sum(tag == 0x803 for tag, _, _ in self.options.transactions) < 4 or
                self.acknowledged != self.received or b'VID21 4 ' not in uart):
            raise RuntimeError('four-AU DSP transport incomplete, inspect aa.json and field log')
        if (len(self.options.pictures) != 4 or any(
                row['consumed'] != row['size'] or not row['packed' if i else 'black']
                for i, row in enumerate(self.options.pictures))):
            raise RuntimeError('unexpected DSP shared output or byte count')
        for pic, ack in zip(self.options.pictures, observations, strict=True):
            if not pic['submit'] <= pic['reply'] <= pic['irq_ack'] <= ack['ticks']:
                raise RuntimeError('out of order DSP or AA completion')
        if [r['decode_replies'] for r in observations] != [1,2,3,4]:
            raise RuntimeError('decode reply count mismatch at AA ACK')
        if [r['ack'] for r in observations if r['exact']] != [2, 3, 4]:
            raise RuntimeError('ACK-time UYVY plane or LCD mismatch, inspect aa.json')
        if options.detach and not released:
            raise RuntimeError('virtual USB detach or stock display release incomplete')
        raise Done


def main():
    global options
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ce-build', type=Path, help='required for generated AUs except integer control')
    p.add_argument('--lib', type=Path, required=True)
    p.add_argument('--bridge', type=Path, default=BASE/'ti-codec-static/rom/dsp_bridge.dll')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--ticks', type=int, default=1800*32768)
    p.add_argument('--check', action='store_true', help='audit only, do not start CE')
    p.add_argument('--decoder', choices=['dsp','integer','h264bsd'], default='dsp')
    p.add_argument('--repeat', type=int, choices=range(1,21), default=1)
    p.add_argument('--safety', action='store_true', help='exercise virtual MICOM reverse and touch')
    p.add_argument('--detach', action='store_true', help='require USB detach and projection release after ACK 4')
    p.add_argument('--scalar', action='store_true', help='stage pinned scalar decoder in temporary guest only')
    p.add_argument('--samsung-replay', choices=['1-1'],
                   help='PC only: authenticate a phone once, then replay four AUs over a virtual AA session')
    options = p.parse_args()
    if options.repeat > 1 and (options.safety or options.samsung_replay or not options.detach):
        p.error('repeat requires generated AUs with --detach and no safety scenario')
    if options.decoder != 'dsp' and (options.samsung_replay or options.safety):
        p.error('private replay and safety runs are DSP tests')
    if options.decoder == 'integer':
        options.scalar = True
        options.ce_build = WORK/'accel11-usb/guard16/isolated-field-diagnostic-batch'
        if digest(options.ce_build/'i30usb.dll') != '2d42595fdcf8d1234ae27744561760249aa25d671d9a26703a097ab0bd1c9dc6':
            raise ValueError('unexpected software control')
    if not options.samsung_replay and options.ce_build is None:
        p.error('provide --ce-build for the generated fixture')
    if options.samsung_replay and not options.scalar:
        p.error('private replay requires --scalar')
    from i30_receiver.schema import _pool
    _pool()
    for f in (options.bridge, options.lib, DISK, SDK/'i30ddraw.dll'):
        f.resolve(strict=True)
    if not __debug__ or shutil.disk_usage(WORK).free < 10*2**30:
        raise RuntimeError('require assertions and 10 GiB free')
    if digest(IMAGE) != '9a67df9bd7c636897a4ca69274eafba03436b8128f9cabede3ed9e11a602ed5c':
        raise ValueError('unexpected source image')
    inspect_ce_pe.ROM_EVIDENCE = EXPORTS
    v.rom_exports = lambda: inspect_ce_pe.rom_exports(EXPORTS)
    if not options.samsung_replay:
        v.load_ce_candidate(options.ce_build)
        if options.decoder == 'dsp':
            abi = json.loads((options.ce_build/'abi.json').read_bytes())['i30usb.dll']
            if abi.get('device_build') or abi.get('vid1_stock_stream') != STREAM:
                raise ValueError('requires stock PC build')
        options.source = Source()
        print('fixture', options.source.hashes, flush=True)
    if options.check:
        return
    options.output.mkdir(parents=True)
    with TemporaryDirectory(dir=options.output) as work:
        image = IMAGE
        if options.scalar:
            from stage_ff10 import PINS, pinned
            from ce9_stage_probe import inventory, PyFatFS
            image = Path(work)/'trial.img'
            shutil.copyfile(IMAGE, image)
            before = inventory(IMAGE)
            path = '/Application/NAVI/i30sf9.dll'
            with PyFatFS(str(image), offset=1048576, preserve_case=True) as fs:
                if fs.exists(path):
                    raise ValueError('unexpected scalar decoder')
                fs.writebytes(path, pinned(WORK/'accel9-ce/probe3/i30sf9.dll'))
            before[path.casefold()] = PINS['i30sf9.dll']
            if inventory(image) != before:
                raise ValueError('unexpected trial change')
        if options.samsung_replay:
            from oasis_phone_dsp import receive
            from build_ff10 import compile_phone
            units = receive(4).units
            if len(units) != 4:
                raise ValueError('requires four complete packets')
            options.source = Source(units)
            references(units)
            with TemporaryDirectory() as temp:
                options.ce_build = compile_phone(units, Path(temp))
                v.load_ce_candidate(options.ce_build)
                launch(image)
        else:
            launch(image)


def launch(image):
    if options.safety:
        from oasis_aa_safety import SafetyMixin
        class SafetyRun(SafetyMixin, Run):
            pass
        v.NativeIntegrationRun = SafetyRun
    else:
        v.NativeIntegrationRun = Run
    # Select the harness streaming runner. Run supplies only the four pinned AUs.
    sys.argv = list(map(str, [sys.argv[0], '--image', image, '--manifest',
        BASE/'gd13my-final-recovery/publisher-manifest.json', '--disk', DISK,
        '--rom', BASE.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel',
        '--compiler', 'C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe',
        '--openssl', 'C:/Program Files/Git/usr/bin/openssl.exe', '--output', options.output,
        '--seconds', 1850, '--boot-clock-mhz', 4.5, '--usb-clock-mhz', 16,
        '--native-menu', BASE/'gd13my-final-recovery/stock-GDdNavi.exe',
        '--native-menu-touch', 400, 400, '--stock-ui', '--auto-preferences', 'off',
        '--calibrate', '--host-filetime', '--guest-rtc', '--stream-frames', 12, '--fps', 30,
        '--gearhead-startup', 'request', '--gearhead-av', 'inactive', '--audio-route',
        'stock-bt-compat', '--min-free-gib', 8, '--ce-build', options.ce_build,
        '--ce-ddraw-provider', SDK, '--field-log', '--acceleration',
        'directdraw' if options.decoder == 'h264bsd' else 'dsp']))
    if options.safety:
        sys.argv.extend(['--camera', '--rear-camera-source'])
    try:
        v.main()
    except Done:
        print('Four-AU guest verification passed', options.decoder)


if __name__ == '__main__':
    main()
