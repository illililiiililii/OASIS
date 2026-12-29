"""PC-only .061 WinCE plus MUSB Samsung relay. Numeric evidence, no media exports."""
import argparse
import hashlib
import json
import mmap
import psutil
from pathlib import Path
from queue import SimpleQueue
import shutil
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic

from ce9_stage_probe import PyFatFS, fat32_inventory, verify_allocation
from gd13my_display import LcdDisplay, uyvy_layout
from gd13my_guest_clock import install_test_filetime
from gd13my_guest_phone_guard import install_phone_event_guard
from gd13my_rtc import EpsonRtc
from gd13my_usb_pc import PhonePort
from oasis_aa_guest import BASE, DISK, EXPORTS, WORK, digest, inspect_ce_pe, sha, v
from oasis_guest_core import DspMixin
from stage_ff10 import PINS

SOURCE = WORK/'accel11-usb/contiguous/phone.img'
BUILD = WORK/'accel11-usb-reacquire/stream23/isolated-field-diagnostic-batch'
ROM = BASE.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'
NAV = BASE/'gd13my-final-recovery/stock-GDdNavi.exe'
PORT = '1-1'
ACK = b'VID23 ACK'
AUTH = b'i30 CE authenticated service discovery completed.'
RELEASE = b'i30 CE projection released the display.'


def inventory(image):
    with image.open('rb') as src, mmap.mmap(src.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        with memoryview(mm)[1048576:] as volume:
            meta = fat32_inventory(volume, 2048)
    if not meta['fats_equal']:
        raise ValueError('FAT mismatch')
    with PyFatFS(str(image), offset=1048576, read_only=True) as fs:
        files = list(fs.walk.files('/'))
        verify_allocation(fs, files, meta['data_clusters'])
        return {p.casefold(): sha(fs.readbytes(p)) for p in files}


def stage(image, build=BUILD):
    if digest(SOURCE) != 'a3628e5840215b24ce104cd932ded76ae2eda59ea7439144583db6eb10754a06':
        raise ValueError('unexpected private fixture')
    inspect_ce_pe.ROM_EVIDENCE = EXPORTS
    v.rom_exports = lambda: inspect_ce_pe.rom_exports(EXPORTS)
    files = v.load_ce_candidate(build)
    abi = json.loads((build/'abi.json').read_bytes())['i30usb.dll']
    if (abi.get('device_build') or not abi.get('vid1_stream23')
            or ACK.decode().encode('utf-16le') not in files['i30usb.dll']):
        raise ValueError('requires stream23 PC build')
    files.pop('i30aa.exe')
    files['VID23.PC'] = b'PC23'
    names = inventory(SOURCE)
    root = '/Application/NAVI/'
    if (len(names) != 128 or (root+'VID23.PC').casefold() in names or
            any(names.get((root+name).casefold()) != PINS[name] for name in ('i30sf9.dll', 'i30ddraw.dll'))):
        raise ValueError('unexpected scalar or DirectDraw provider')
    with SOURCE.open('rb') as src, image.open('xb') as dst:
        shutil.copyfileobj(src, dst)
    with PyFatFS(str(image), offset=1048576, preserve_case=True) as fs:
        for name, data in files.items():
            path = root + name
            if name != 'VID23.PC':
                fs.remove(path)
            fs.writebytes(path, data)
            names[path.casefold()] = sha(data)
    if inventory(image) != names:
        raise ValueError('unexpected trial mutation')
    return abi['sha256']


class Samsung(PhonePort):
    closed = False

    def __init__(self, port=PORT):
        if port not in (PORT, '1-2'):
            raise ValueError('unverified PC phone port')
        super().__init__(port, None, lambda _: None, wait_for_test=True)
        discover = self.backend.devices
        self.seen_samsung = False

        def checked(inventory):
            rows = [row for row in inventory if row.port == port]
            if not rows:
                return []
            if len(rows) != 1 or rows[0].mass_storage:
                raise ValueError(f'require one phone on port {port}')
            pair = rows[0].vendor, rows[0].product
            if pair == (0x04e8, 0x6860):
                self.seen_samsung = True
            elif not self.seen_samsung or pair != (0x18d1, 0x2d01):
                raise ValueError(f'start in Samsung normal mode on port {port}')
            return rows

        self.checked_inventory = checked
        self.backend.devices = lambda: checked(discover())

    def require_normal(self):
        # Enumeration only. Do not let this snapshot authorize later AOA.
        try:
            rows = self.backend.devices()
            if not rows or (rows[0].vendor, rows[0].product) != (0x04e8, 0x6860):
                raise ValueError('missing normal Samsung on the selected port')
        finally:
            self.seen_samsung = False

    def reconnect(self):
        if not self.closed:
            super().reconnect()

    def shutdown(self):
        if not self.closed:
            self.closed = True
            super().shutdown()


def screen(machine, pic):
    report, frame = machine.display.capture_rgb(machine.cpu.mem_read, machine.contains_ram)
    result = dict(visible=False, overlays=report.get('uyvy_planes', 0))
    if not frame or (report['width'], report['height']) != (800, 480):
        return result
    result['lcd_rgb'] = sha(frame[-1152000:])
    if result['overlays'] != 1:
        return result
    for vid, regs in enumerate(machine.display.uyvy, 1):
        layout = uyvy_layout(regs, 800, 480, machine.contains_ram)
        if not layout or layout[1:7] != (0, 0, 800, 480, 800, 480):
            continue
        pa, *_, stride, size = layout
        data = machine.cpu.mem_read(pa, size)
        if stride == 1600:
            # Contiguous UYVY: preserve the exact first 480 rows without
            # allocating 480 row slices before joining them.
            packed = bytes(memoryview(data)[:1600 * 480])
        else:
            packed = b''.join(data[i*stride:i*stride+1600] for i in range(480))
        rendered = machine.reference_display.convert_uyvy(packed, 800, 480, 1600, (800, 480))
        packed_hash = sha(packed)
        arrived = packed_hash == pic['packed_sha256']
        scanned = sha(rendered) == result['lcd_rgb']
        result.update(vid=vid, plane_pa=pa, plane_sha256=packed_hash,
                      dsp_matches_plane=arrived, plane_matches_lcd=scanned,
                      visible=arrived and scanned)
    return result


class Run(DspMixin, v.NativeMenuVideoRun):
    native_menu_touch = (400, 400)

    def flush_serial(self):
        self.uart.drain_diagnostics()

    def inspect_projection(self):
        self.next_frame_time = monotonic() + 0.15

    def monitor(self, args, log):
        self.args, self.log = args, log
        self.uart.trace_limit = 64*1024**2
        self.process = psutil.Process()
        self.reference_display = LcdDisplay()
        self.started = self.last_progress = monotonic()
        self.next_check = self.uart_pos = self.acks = self.verified = 0
        self.observed = self.previous_ack_tick = 0
        self.authenticated = self.released = False
        self.first = self.reason = None

    def record(self, event, **data):
        row = dict(event=event, t=round(monotonic()-self.started, 4), ticks=self.clock_ticks(),
                   ack=self.acks, pictures=len(self.options.pictures), verified=self.verified, **data)
        print(json.dumps(row), file=self.log, flush=True)
        if event != 'ack' or self.acks <= 4 or self.acks % 25 == 0:
            print(row, flush=True)

    def stop_trial(self, reason):
        if self.reason is None:
            self.reason = reason
            self.record('detach', reason=reason)
            self.detached_at = len(self.uart.output)
            self.stop_at = monotonic() + 40
            self.phone_port.shutdown()

    stream_base = 0

    def sample(self):
        self.acks += 1
        now = monotonic()
        pics = self.options.pictures
        if len(pics) == self.observed:
            self.record('ack-no-picture')
            if self.observed != self.stream_base:
                self.stop_trial('missing DSP output')
            return
        replies = pics[self.observed:]
        retry = (self.observed == self.stream_base and len(replies) == 2 and replies[0]['black']
                 and replies[0]['input_sha256'] == replies[1]['input_sha256'])
        if len(replies) != 1 and not retry:
            self.stop_trial('unmatched DSP replies')
            return
        pic = replies[-1]
        lcd = screen(self, pic)
        tick = self.clock_ticks()
        good = self.authenticated and lcd['visible'] and lcd['vid'] == 2
        previous = self.previous_ack_tick
        for item in replies:
            self.observed += 1
            good = (good and item['fenced'] and not item['status']
                    and not item['outside'] and not item['missing']
                    and previous <= item['submit'] <= item['reply']
                    <= item.get('irq_ack', -1) <= item.get('released', -1) <= tick
                    and item['size'] == item['consumed'] and item['seq'] == self.observed-self.stream_base)
            previous = item.get('released', -1)
        if retry and pic['black'] and not pic.get('normal_black_retry'):
            good = False
        if good:
            self.verified += 1
            if self.first is None:
                self.first = now
        ct = self.process.cpu_times()
        self.record('ack', lcd=lcd, normal_black_retry=pic.get('normal_black_retry'), host_dsp_ns=sum(item['host_dsp_ns'] for item in replies), retry=retry, cpu=ct.user+ct.system,
                    rss=self.process.memory_info().rss, **v.sample_free_pages(self), seq=pic['seq'], size=pic['size'], consumed=pic['consumed'],
                    submit=pic['submit'], reply=pic['reply'], output_pa=pic['output_pa'],
                    irq_ack=pic.get('irq_ack'), retired=pic.get('released'),
                    missing=pic['missing'], fenced=pic['fenced'], black=pic['black'],
                    packed_sha256=pic['packed_sha256'], interval_ms=round((now-self.last_progress)*1000, 1))
        self.previous_ack_tick = tick
        self.last_progress = now
        if not good:
            self.stop_trial('unverified DSP or scanout')
        elif (self.args.output/'STOP').is_file():
            # Finish at an observed ACK, while the guest can still release
            # its display and device. This is never a duration pass.
            self.stop_trial('operator stop')
        elif self.args.soak_seconds:
            if self.first is not None and now-self.first >= self.args.soak_seconds:
                self.stop_trial('target')
        elif self.verified >= self.args.frames:
            self.stop_trial('target')

    def check_trial(self):
        now = monotonic()
        serial = self.uart.output
        if self.uart_pos < len(serial):
            for marker in (AUTH, ACK, RELEASE, b'Entering software fallback.', b'VID23 reference gap.', b'VID23 startup fill.', b'VID23 recovery waits for IDR.'):
                count = serial.count(marker, max(0, self.uart_pos-len(marker)+1))
                if not count:
                    continue
                if marker == AUTH:
                    self.authenticated = True
                    self.last_progress = now
                    self.record('authenticated')
                elif marker == ACK:
                    if count > 1:
                        self.stop_trial('coalesced ACKs')
                    elif self.reason is None:
                        self.sample()
                elif marker == RELEASE:
                    self.released = True
                    self.stop_trial('unexpected release')
                else:
                    self.record(marker.decode())
                    if marker.startswith((b'Entering', b'VID23 reference')):
                        self.stop_trial('fallback')
            self.uart_pos = len(serial)
        if self.reason is not None:
            if RELEASE in serial[self.detached_at:]:
                self.expect_manual_return = False
                self.released = v.NativeIntegrationRun.detach_finished(self)
            if self.released or now >= self.stop_at:
                self.closing.set()
                self.cpu.emu_stop()
        elif now > self.next_check:
            self.next_check = now+1
            if self.verified and now-self.last_progress > 20 and now >= getattr(self, 'idle_at', 0):
                self.record('idle', idle_seconds=round(now-self.last_progress, 1))
                self.idle_at = now+20
            if shutil.disk_usage(WORK).free < 9*1024**3:
                self.stop_trial('space')
            elif self.uart.truncated_bytes:
                self.stop_trial('UART overflow')
            elif now-self.last_progress > (120 if self.authenticated else 900):
                self.stop_trial('no progress')

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if len(self.uart.output) > self.uart_pos or monotonic() >= self.next_check:
            self.check_trial()

    def service_panel(self):
        # On a running board, defer sampling until DspMixin.poll_devices has
        # observed the ARM release. An idle guest still needs a watchdog.
        if self.idle_blocked:
            self.check_trial()
        return super().service_panel()


def launch(args, image, tmp):
    settings = v.bench_settings(DISK, tmp, 'stock-bt-compat', True, acceleration='dsp')
    v.verify_stock(v.NAVIGATION, NAV.read_bytes())
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND = 4500000
    with DISK.open('rb') as src, image.open('rb') as app, (args.output/'live.jsonl').open('x') as log:
        media = v.AppPartitionOverlay(src, app)
        card = v.ReadOnlyHsMmc(media, first_lba=v.DISK_START_LBA,
                               writable_lbas=(v.DISK_START_LBA, v.DISK_START_LBA+DISK.stat().st_size//512))
        card.overlay.update(settings)
        phone = Samsung()
        try:
            run = Run(ROM.read_bytes(), card, v.IgnoreViewerMessages(), SimpleQueue(), Event(), Event(),
                      tmp/'trial', phone_port=phone, display_mode=2, auto_calibrate=True,
                      assist_navi_start=True, assist_touch_calibration=True, usb_clock_units=64000000,
                      rtc=EpsonRtc(), virtual_bluetooth=True, virtual_radio=True,
                      virtual_dmb=True, dmb_connected=False, virtual_camera=True)
            run.monitor(args, log)
            install_phone_event_guard(run)
            install_test_filetime(run)
            run.attach_dsp(args)
            try:
                run.stock_renderer = v.GuestGL(run, NAV)
                try:
                    report = run.run_window(1000 + max(args.soak_seconds, 20*args.frames))
                finally:
                    run.stock_renderer.close()
            finally:
                run.close_dsp()
            run.record('end', reason=run.reason, stop=report['stop'], released=run.released,
                       irq26=run.irq_counts.get(26, 0), received=run.received,
                       acknowledged=run.acknowledged, retired=run.options.surface.retired)
            if (run.reason not in ('target', 'operator stop') or not run.released or report['stop'] == 'guest_error'
                    or run.received != run.acknowledged or run.observed != run.options.surface.retired
                    or run.observed != len(run.options.pictures)):
                raise RuntimeError('incomplete direct phone trial')
        finally:
            phone.shutdown()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--samsung-port', required=True, choices=[PORT])
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--lib', required=True, type=Path)
    p.add_argument('--bridge', type=Path, default=BASE/'ti-codec-static/rom/dsp_bridge.dll')
    p.add_argument('--ce-build', type=Path, default=BUILD)
    p.add_argument('--frames', type=int, default=4)
    p.add_argument('--soak-seconds', type=int, default=0)
    p.set_defaults(stream23=True, ticks=86400*32768)
    args = p.parse_args()
    if not __debug__ or args.frames < 2 or args.soak_seconds < 0 or shutil.disk_usage(WORK).free < 10*1024**3:
        p.error('require assertions, >=2 frames, nonnegative soak and 10 GiB free')
    args.lib.resolve(strict=True)
    args.bridge.resolve(strict=True)
    args.output.mkdir(parents=True)
    with TemporaryDirectory(dir=args.output) as directory:
        tmp = Path(directory)
        image = tmp/'trial.img'
        print('stream23', stage(image, args.ce_build), flush=True)
        launch(args, image, tmp)
