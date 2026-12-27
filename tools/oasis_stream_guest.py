"""PC only. Generated multi-GOP AA stream over virtual TLS to a disposable .061 guest."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

import psutil
import inspect_ce_pe
import verify_gd13my_virtual_phone as v
from ce9_stage_probe import inventory, PyFatFS
from gd13my_display import LcdDisplay
from oasis_aa_guest import BASE, DISK, EXPORTS, IMAGE, SDK, WORK, digest, sha, snapshot
from oasis_guest_core import DspMixin
from sps15 import inspect
from stage_ff10 import pinned
from verify_ce_vid1_matrix import decoder, planar_bytes

MODES = {'dsp': 'dsp', 'integer': 'directdraw', 'h264bsd': 'directdraw'}


class Source:
    """Single-reference constrained Baseline with moving luma and chroma."""
    def __init__(self, count, gop):
        self.units, self.keys = [], []
        enc = v.av.CodecContext.create('libx264', 'w')
        enc.width, enc.height, enc.pix_fmt = 800, 480, 'yuv420p'
        enc.framerate, enc.time_base, enc.thread_count = 30, Fraction(1, 30), 1
        enc.options = dict(preset='veryfast', profile='baseline', tune='zerolatency',
                           level='3.1', qp='24')
        enc.options['x264-params'] = f'keyint={gop}:scenecut=0:bframes=0:ref=1:repeat-headers=1'
        for idx in range(count):
            frame = v.av.VideoFrame(800, 480, 'yuv420p')
            frame.pts = idx
            for c, plane in enumerate(frame.planes):
                row = bytes(32+24*((x//(29-5*c)+c) % 8) for x in range(plane.width))
                shift = idx*(c+3) % len(row)
                plane.update((row[shift:]+row[:shift]+bytes(plane.line_size-plane.width))*plane.height)
            packet, = enc.encode(frame)
            au = bytes(packet)
            if not 0 < len(au) <= 300*1024 or packet.is_keyframe != (idx % gop == 0):
                raise ValueError('unexpected AU size or GOP')
            if packet.is_keyframe:
                info = inspect(au)
                s = info['sps']
                if (not info['idr'] or info['pps']['cabac'] or s['profile_idc'] != 66
                        or s['level_idc'] != 31 or s['max_num_ref_frames'] != 1
                        or s['visible'] != [800, 480] or s['timing']['scale_over_two_ticks'] != '30'):
                    raise ValueError('unexpected IDR parameters')
            self.units.append(au)
            self.keys.append(packet.is_keyframe)
        if enc.encode(None):
            raise ValueError('delayed frame')
        self.hashes = list(map(sha, self.units))

    def encode(self, frame):
        packet = v.av.Packet(self.units[frame.pts])
        packet.is_keyframe = self.keys[frame.pts]
        return [packet]


def reference(codec, display, au):
    frame, = codec.decode(v.av.Packet(au))
    if frame.is_corrupt or (frame.width, frame.height) != (800, 480):
        raise ValueError('invalid software reference')
    yuv = planar_bytes(frame)
    packed = bytearray(768000)
    packed[1::2] = yuv[:384000]
    for y in range(480):
        j = (y//2)*400
        packed[1600*y:1600*(y+1):4] = yuv[384000+j:384400+j]
        packed[1600*y+2:1600*(y+1):4] = yuv[480000+j:480400+j]
    return dict(uyvy=sha(packed), rgb=sha(display.convert_uyvy(
        bytes(packed), 800, 480, 1600, (800, 480))))


def validate(args, info, uart, field=None):
    n, source = args.count, args.source
    rows, pics = info['observations'], info['pictures']
    dsp = args.decoder == 'dsp'
    # A black startup surface is consumed and retired, then the same IDR is
    # submitted with a fresh sequence number before its single wire ACK.
    retry = int(bool(dsp and pics and pics[0]['black'] and args.drop_fence != 1))
    info['startup_retries'] = retry
    expected = (args.drop_fence or n+retry) if dsp else 0
    if (info['stop'] == 'guest_error' or not info['released'] or not info['tls']
            or not n == info['sent'] == info['acks'] == len(rows)
            or [t['h264_sha256'] for t in info['timing']] != source.hashes
            or [t['keyframe'] for t in info['timing']] != source.keys
            or len(pics) != expected or sum(t[0] == 0x803 for t in info['transactions']) != expected
            or info['received'] != info['acknowledged']
            or info['retired'] != expected-int(bool(args.drop_fence))):
        raise ValueError('incomplete transport, firmware exchange or detach')
    if uart.count(b'VID23 startup fill') != retry:
        raise ValueError('missing startup fill')
    if (b'FF10: first 800x480' in uart) != (args.decoder == 'integer' or bool(args.drop_fence)):
        raise ValueError('unexpected scalar route')
    if (b'FF10: open fallback' in uart) != (args.decoder == 'h264bsd') or any(
            s in uart for s in (b'FF10: first fallback', b'FF10: lost reference')):
        raise ValueError('unexpected software decoder change')
    if (b'i30 DSP buffers quarantined' in uart) != bool(args.drop_fence):
        raise ValueError('failed fence did not quarantine the output')
    interrupted = None
    if args.reverse_at:
        reverse = info['reverse']
        request = reverse['events'][0] if reverse['events'] else {}
        trigger = pics[args.reverse_at-1+retry]
        if (reverse['state'] != 'complete' or request.get('event') != 'queued-during-qdma'
                or request['sent'] != args.reverse_at or request['acks'] != args.reverse_at-1
                or request['focus'] != 1 or request['replies'] != args.reverse_at-1+retry
                or not trigger['submit'] <= request['tick'] <= trigger['reply']):
            raise ValueError('unverified QDMA preemption, camera scanout or restoration')
        if args.independent_dsp:
            drains = [r for r in reverse['events'] if r['event']=='uart-drained-during-qdma']
            samples = [r for r in reverse['events'] if r['event']=='camera-visible']
            states = [r['event'] for r in reverse['events'] if r['event']!='camera-visible']
            if (states != ['queued-during-qdma', 'uart-drained-during-qdma', 'focus-yielded',
                           'reverse-cleared', 'focus-restored', 'projection-resumed']
                    or len({r['number'] for r in samples}) < 2
                    or any(r['focus'] != 2 or r['sent'] != args.reverse_at for r in samples)
                    or any(l['tick'] > r['tick'] for l,r in zip(reverse['events'],reverse['events'][1:]))
                    or reverse['events'][-1]['acks'] <= args.reverse_at):
                raise ValueError('camera ownership sequence')
            if (not 0 < request['split_bytes'] < request['row_bytes'] or len(drains) != 1
                    or drains[0]['replies'] != request['replies']
                    or not request['tick'] < drains[0]['tick'] <= trigger['reply']):
                raise ValueError('no ARM UART progress inside partial DMA')
            from oasis_preempt24 import audit
            interrupted = audit(info, field, uart, args.reverse_at)
            info['interrupted_scanout'] = interrupted
            info['aa_lcd_frames'] = n-int(bool(interrupted))
    # Decode independently after the guest stops. No reference bytes enter the guest.
    codec, display = decoder(), LcdDisplay()
    previous = completed = 0
    for i, row in enumerate(rows, 1):
        ref = reference(codec, display, source.units[i-1])
        row['reference'] = ref
        end = min(i+retry, expected)
        # The preemption audit independently requires a suppressed frame
        # and a known camera or pre-camera scanout. Still verify DSP bytes.
        suppressed = bool(interrupted and i == args.reverse_at)
        if (row['ack'] != i or row['decode_replies'] != end
                or row['ticks'] < previous or (not suppressed and row['rgb'] != ref['rgb'])):
            raise ValueError(f'ACK order, reply count or LCD mismatch at {i}')
        for seq in range(completed+1, end+1):
            pic = pics[seq-1]
            pic['au'] = i
            fill = seq == 1 and pic['black']
            if (pic['seq'] != seq or not pic['size'] == pic['consumed'] == len(source.units[i-1])
                    or not previous <= pic['submit'] <= pic['reply'] <= pic['irq_ack'] <= row['ticks']
                    or pic['input_sha256'] != source.hashes[i-1] or pic['status']
                    or pic['outside'] or pic['missing'] or pic['fenced'] != (seq != args.drop_fence)
                    or (not fill and pic['packed_sha256'] != ref['uyvy'])):
                raise ValueError(f'firmware order, input or output mismatch at submission {seq}')
            if pic['fenced']:
                if not pic['irq_ack'] <= pic['released'] <= row['ticks']:
                    raise ValueError(f'lease release mismatch at submission {seq}')
                previous = pic['released']
            elif 'released' in pic:
                raise ValueError('unfenced surface unexpectedly reused')
        if not suppressed and end > completed and pics[end-1]['fenced']:
            planes = row['planes']
            if (len(planes) != 1 or (args.independent_dsp and planes[0]['vid'] != 2)
                    or tuple(planes[0]['layout'][1:7]) != (0, 0, 800, 480, 800, 480)
                    or planes[0]['uyvy'] != ref['uyvy']):
                raise ValueError(f'active UYVY plane mismatch at {i}')
            if args.independent_dsp:
                layout = planes[0]['layout']
                pa = pics[end-1]['output_pa']
                row['dsp_dss_overlap'] = pa < layout[0]+layout[8] and layout[0] < pa+768000
                if row['dsp_dss_overlap']:
                    raise ValueError('unapproved alias between DSP and scanout')
        completed = end
        previous = row['ticks']
    if codec.decode(None):
        raise ValueError('unaccounted decoder output')


def validate_sessions(args, info, uart):
    sessions = info['sessions']
    if (info['stop'] == 'guest_error' or info['truncated'] or len(sessions) != args.repeat
            or sum(len(s['transactions']) for s in sessions) != info['transactions']
            or sum(s['retired'] for s in sessions) != info['retired']):
        raise RuntimeError('incomplete reconnect run')
    for session in sessions:
        serial = uart[session['uart_start']:session['uart_end']]
        tags = [t[0] for t in session['transactions']]
        video = [tag for tag in tags if tag in (0x802, 0x803)]
        expected = [0x802]+[0x803]*len(session['pictures']) if args.decoder == 'dsp' else []
        if (video != expected or len(tags) != session['acknowledged']
                or session['uart_acks'] != args.count or not session['menu_restored']):
            raise ValueError(f"transaction or wire ACK mismatch in session {session['session']}")
        validate(args, session, serial)
        session['verified'] = True


class Reverse:
    """Sync queues before QDMA. Independent pauses inside the first row
    until ARM drains the virtual UART. Neither models bus timings.
    """
    def __init__(self, machine, seq):
        if not machine.camera or machine.rear_camera is None:
            raise ValueError('missing virtual rear camera')
        self.machine, self.seq = machine, seq
        self.state, self.active = 'armed', False
        self.events, self.numbers = [], set()

    def record(self, event, **extra):
        m = self.machine
        p = m.phone_port
        row = dict(event=event, tick=m.clock_ticks(), focus=p.focus, sent=p.sent,
                   acks=p.acks, camera_frames=m.rear_camera.frames, **extra)
        self.events.append(row)
        print('rear', row, flush=True)

    def dma(self, dst, a, b):
        m = self.machine
        proof = m.options.surface
        if self.state != 'armed' or m.phone_port.sent != self.seq or not proof.active:
            return
        p = m.phone_port
        p.frames = self.seq
        p.video_paused = True
        self.start = m.rear_camera.frames
        self.active = True
        m.micom.report_rear_view(True)
        self.record('queued-during-qdma', dst=dst, row_bytes=a, rows=b,
                    split_bytes=a//2 if m.independent else 0,
                    stores=proof.foot.stores, replies=len(m.options.pictures))
        self.state = 'yield'
        self.deadline = m.clock_ticks()+15*32768
        if m.independent:
            queued = len(m.micom.uart.input)
            if queued < 8:
                raise ValueError('rear packet not queued')

            def drained():
                if m.micom.uart.input:
                    return False
                if not proof.active or m.pending or m.session.job.done():
                    raise ValueError('DMA resumed before UART consumption')
                self.record('uart-drained-during-qdma', queued=queued, replies=len(m.options.pictures))
                return True
            return drained

    def clear(self):
        if self.active:
            self.machine.micom.report_rear_view(False)
            self.active = False
            self.record('reverse-cleared')

    def poll(self):
        if self.state in ('armed', 'complete', 'failed'):
            return
        m = self.machine
        now, p = m.clock_ticks(), m.phone_port
        if now > self.deadline or (self.state != 'resume' and p.sent != self.seq):
            self.record('timeout-or-unexpected-send', phase=self.state)
            self.clear()
            self.state = 'failed'
            m.closing.set()
            m.cpu.emu_stop()
            return
        if self.state == 'yield' and p.focus == 2:
            self.record('focus-yielded')
            self.state = 'rear'
            self.hold, self.sample = now+3*32768, now
            self.deadline = now+12*32768
        elif self.state == 'rear':
            if p.focus != 2:
                self.record('unexpected-focus')
                self.clear()
                self.state = 'failed'
                m.closing.set()
                m.cpu.emu_stop()
                return
            if now < self.sample or m.rear_camera.frames <= self.start:
                return
            self.sample = now+32768//5
            from oasis_aa_safety import SafetyMixin
            number = SafetyMixin.safety_number(m)
            if number is None:
                return
            if number not in self.numbers:
                self.numbers.add(number)
                if m.config.snapshot_audit or m.config.snapshot_reuse:
                    frame = snapshot(m, [])
                    self.record('camera-visible', number=number, rgb=frame['rgb'])
                else:
                    self.record('camera-visible', number=number)
            if len(self.numbers) >= 2 and now >= self.hold:
                self.clear()
                self.state = 'return'
                self.deadline = now+15*32768
        elif self.state == 'return' and p.focus == 1:
            self.record('focus-restored')
            self.state = 'resume'
            self.deadline = now+30*32768
            p.frames = m.config.count
            p.video_paused = False
        elif self.state == 'resume' and p.acks > self.seq and p.focus == 1:
            self.record('projection-resumed')
            self.state = 'complete'


class Done(Exception):
    pass


class Run(DspMixin, v.NativeIntegrationRun):
    def inspect_projection(self):
        self.next_frame_time = monotonic()+0.1

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if self.reverse:
            self.reverse.poll()
        if self.menu_offset is not None:
            if self.clock_ticks() > self.menu_limit:
                raise RuntimeError('navigation menu not restored after detach')
            if v.NAVIGATION_MENU_ACK not in self.uart.output[self.menu_offset:]:
                return
            if self.next_launch is None:
                self.next_launch = monotonic()+2
                return
            if monotonic() < self.next_launch:
                return
            self.menu_offset = self.next_launch = None
            self.finish_session()
            if len(self.sessions) == self.config.repeat:
                self.closing.set()
                cpu.emu_stop()
                return
            self.replace_phone(attach=False)
            self.start_session()
            self.finish_tick = self.detached_at = None
            self.tap(*self.native_menu_touch)
            return
        if self.phone_port.acks < self.config.count:
            return
        tick = self.clock_ticks()
        if self.finish_tick is None:
            self.finish_tick = tick+2*32768
            self.phone_port.quiescing = True
        if tick < self.finish_tick:
            return
        if self.detached_at is None:
            self.detached_at = len(self.uart.output)
            self.phone_port.controller.set_cable(False)
            self.finish_tick = tick+32768
            self.release_limit = tick+45*32768
            return
        if not self.detach_finished() and tick < self.release_limit:
            return
        if self.config.repeat > 1:
            if not self.detach_finished():
                raise RuntimeError('display, listener or projection still active')
            self.menu_offset = len(self.uart.output)
            self.menu_limit = tick+60*32768
            self.micom.reply(v.NAVIGATION_MENU_PACKET)
            return
        self.closing.set()
        cpu.emu_stop()

    def run_window(self, seconds):
        args = self.config
        reader = None
        if args.snapshot_audit or args.snapshot_reuse:
            from oasis_perf_snapshot import install_snapshot_reader
            reader = install_snapshot_reader(self, audit=args.snapshot_audit)
        self.finish_tick = self.detached_at = None
        self.expect_manual_return = args.repeat > 1
        self.menu_offset = self.next_launch = None
        self.sessions = []
        if args.repeat > 1:
            self.uart.trace_limit = max(self.uart.trace_limit, args.repeat*(65536+args.count*64))
        phone = self.phone_port
        phone.encoder, phone.frames = args.source, args.count
        observations = []
        process = psutil.Process()
        original = phone.video_ack

        def ack():
            if args.independent_dsp:
                proof = self.options.surface
                if proof.active or proof.pending or self.pending or (self.session and self.session.job):
                    raise ValueError('wire ACK ahead of DSP reply or IRQ')
                if proof.published is not None:
                    proof.check_return(self.cpu, self._lease_guard88(self.cpu))
                    self.options.pictures[-1].update(released=self.clock_ticks(), release_at_ack=True)
            original()
            wall = monotonic()
            with process.oneshot():
                ct = process.cpu_times()
                rss = process.memory_info().rss
            row = snapshot(self, [])
            if self.reverse and args.independent_dsp and row['ack'] == args.reverse_at:
                from oasis_aa_safety import SafetyMixin
                row.update(camera_number=SafetyMixin.safety_number(self), focus_at_ack=phone.focus,
                           rear_frames=self.rear_camera.frames, reverse_active=self.reverse.active)
            row.update(host_wall=wall, host_cpu=ct.user+ct.system, host_rss=rss)
            for field in ('exact', 'rgb_matches_au'):
                row.pop(field)
            for plane in row['planes']:
                plane.pop('matches_au')
            row.update(decode_replies=len(self.options.pictures),
                       irq_reads=self.received, irq_ack=self.acknowledged,
                       **v.sample_free_pages(self))
            observations.append(row)
            print('ACK', row['ack'], row['ticks'], row['rgb'], flush=True)

        phone.video_ack = ack
        self.attach_dsp(args)
        self.reverse = Reverse(self, args.reverse_at) if args.reverse_at else None
        if self.reverse:
            if args.independent_dsp:
                self.async_probe = self.reverse.dma
            else:
                self.options.dma_probe = self.reverse.dma
        result = {}

        def capture(uart):
            info = dict(independent_dsp=args.independent_dsp, decoder=args.decoder, gop=args.gop, drop_fence=args.drop_fence,
                        stream_sha256=sha(b''.join(args.source.units)), observations=observations,
                        released=self.detached_at is not None and self.detach_finished(),
                        ticks=self.clock_ticks(), stop=result.get('stop'), tls=phone.tls.ready,
                        sent=phone.sent, acks=phone.acks, timing=phone.timing,
                        pictures=self.options.pictures, transactions=self.options.transactions,
                        irq26=self.irq_counts.get(26, 0), acknowledged=self.acknowledged,
                        received=self.received, usb_sha256=digest(args.ce_build/'i30usb.dll'),
                        engine_sha256=digest(args.lib), verified=False)
            if reader:
                info['snapshot_audit'] = dict(full_compare=reader.audit, hits=reader.hits, misses=reader.misses,
                    changes=reader.changes, fallbacks=reader.fallbacks, compared=reader.compared,
                    sizes=dict(reader.size_counts))
            info['retired'] = self.options.surface.retired
            info['uart_acks'] = uart.count(b'VID23 ACK')
            if len(observations) >= 2:
                first, last = observations[0], observations[-1]
                info['host_between_acks'] = dict(intervals=len(observations)-1,
                    wall_seconds=last['host_wall']-first['host_wall'],
                    process_cpu_seconds=last['host_cpu']-first['host_cpu'],
                    peak_sampled_rss_bytes=max(r['host_rss'] for r in observations),
                    rss_change_bytes=last['host_rss']-first['host_rss'])
            if self.reverse:
                info['reverse'] = dict(state=self.reverse.state, events=self.reverse.events)
            return info

        # One firmware boot spans every connection. Preserve the guest ring,
        # sequence and release state. Only the .802 command can reset sequence.
        def counters():
            return dict(uart=len(self.uart.output), transactions=len(self.options.transactions),
                        irq26=self.irq_counts.get(26, 0), acknowledged=self.acknowledged,
                        received=self.received, retired=self.options.surface.retired)

        def finish_session():
            end = counters()
            part = bytes(self.uart.output[baseline['uart']:end['uart']])
            item = capture(part)
            item.update(session=len(self.sessions)+1, uart_start=baseline['uart'],
                        uart_end=end['uart'], menu_restored=True,
                        transactions=self.options.transactions[baseline['transactions']:end['transactions']])
            for name in ('irq26', 'acknowledged', 'received', 'retired'):
                item[name] = end[name]-baseline[name]
            self.sessions.append(item)
            proof = self.options.surface
            if (proof.active or proof.pending or proof.published is not None or self.pending
                    or self.reply is not None or self.uart.truncated_bytes):
                raise RuntimeError('outstanding DSP transfer or truncated UART after teardown')
            print('menu restored', item['session'], item['retired'], flush=True)

        def start_session():
            nonlocal phone, original, observations, baseline
            phone.video_ack = original
            phone = self.phone_port
            phone.encoder, phone.frames = args.source, args.count
            original = phone.video_ack
            phone.video_ack = ack
            observations = []
            self.options.pictures = []
            baseline = counters()

        if args.repeat > 1:
            baseline = counters()
            self.finish_session, self.start_session = finish_session, start_session
        try:
            result = super().run_window(seconds)
        finally:
            phone.video_ack = original
            if self.reverse:
                self.reverse.clear()
            self.close_dsp()
            uart = bytes(self.uart.output)
            (args.output/'guest.uart').write_bytes(uart)
            if args.repeat == 1:
                info = capture(uart)
            else:
                info = dict(verified=False, repeat=args.repeat, sessions=self.sessions,
                            stop=result.get('stop'), truncated=self.uart.truncated_bytes,
                            transactions=len(self.options.transactions), retired=self.options.surface.retired)
                if len(self.sessions) < args.repeat:
                    info['incomplete'] = capture(uart[baseline['uart']:])
            report = args.output/'stream.json'
            report.write_text(json.dumps(info, indent=2), encoding='utf8')
            with DISK.open('rb') as disk, TemporaryDirectory(dir=args.output) as tmp:
                field = v.read_field_log(disk, self.card, Path(tmp))
                (args.output/'field-diagnostics.log').write_bytes(field)
        try:
            if args.repeat == 1:
                validate(args, info, uart, field)
            else:
                validate_sessions(args, info, uart)
            if reader and (not reader.hits or reader.fallbacks):
                raise ValueError("snapshot reader inactive or outside cache limits")
            if reader and args.reverse_at:
                samples = [r for r in info['reverse']['events'] if r['event']=='camera-visible']
                if (not reader.changes
                        or (reader.audit and reader.compared < len(samples)*2 + args.count)
                        or len({r['rgb'] for r in samples if r['rgb']}) != len(samples)
                        or any(r['rgb'] in {a['rgb'] for a in observations} for r in samples)):
                    raise ValueError('incomplete snapshot or camera audit')
            info['verified'] = True
        finally:
            report.write_text(json.dumps(info, indent=2), encoding='utf8')
        raise Done

def launch(args, image):
    command = [sys.argv[0], '--image', image, '--manifest',
        BASE/'gd13my-final-recovery/publisher-manifest.json', '--disk', DISK,
        '--rom', BASE.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel',
        '--compiler', 'C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe',
        '--openssl', 'C:/Program Files/Git/usr/bin/openssl.exe', '--output', args.output,
        '--seconds', args.seconds, '--boot-clock-mhz', 4.5, '--usb-clock-mhz', 16,
        '--native-menu', BASE/'gd13my-final-recovery/stock-GDdNavi.exe',
        '--native-menu-touch', 400, 400, '--stock-ui', '--auto-preferences', 'off',
        '--calibrate', '--host-filetime', '--guest-rtc', '--stream-frames', max(12, args.count),
        '--fps', 30, '--gearhead-startup', 'request', '--gearhead-av', 'inactive',
        '--audio-route', 'stock-bt-compat', '--min-free-gib', 8, '--ce-build', args.ce_build,
        '--ce-ddraw-provider', args.sdk, '--field-log', '--acceleration', MODES[args.decoder]]
    if args.reverse_at:
        command.extend(['--camera', '--rear-camera-source'])
    class Configured(Run):
        config = args
    with patch.object(v, 'NativeIntegrationRun', Configured), patch.object(sys, 'argv', list(map(str, command))):
        try:
            v.main()
        except Done:
            print('verified', args.count, args.decoder, 'detach', flush=True)
            return
    raise RuntimeError('stream runner did not complete')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--chain39',action='store_true',help='use the revocation-tested A009 DirectDraw provider')
    p.add_argument('--ce-build', type=Path, default=WORK/'accel11-usb-reacquire/stream23/isolated-field-diagnostic-batch')
    p.add_argument('--lib', type=Path, required=True)
    p.add_argument('--bridge', type=Path, default=BASE/'ti-codec-static/rom/dsp_bridge.dll')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--count', type=int, default=32)
    p.add_argument('--gop', type=int, default=30)
    p.add_argument('--seconds', type=int, help='host watchdog, increase for slow emulation')
    p.add_argument('--ticks', type=int, help='guest watchdog in 32768 Hz ticks')
    p.add_argument('--decoder', choices=MODES, default='dsp')
    p.add_argument('--drop-fence', type=int, default=0, help='withhold submission N completion (1-based, startup retry counts)')
    p.add_argument('--check', action='store_true', help='audit inputs without running CE')
    p.add_argument('--reverse-at', type=int, default=0,
                   help='queue virtual reverse at first QDMA of AU N, then verify camera and restoration')
    snapshots = p.add_mutually_exclusive_group()
    snapshots.add_argument('--snapshot-reuse', action='store_true',
                           help='reuse byte-identical LCD reads for one virtual DSP reverse trial')
    snapshots.add_argument('--snapshot-audit', action='store_true',
                   help='PC reverse trial only: compare every cached capture against uncached RGB')
    p.add_argument('--independent-dsp', action='store_true',
                   help='PC only: nonblocking .803 using a private DSP arena')
    p.add_argument('--repeat', type=int, default=1,
                   help='number of full virtual AA sessions in one boot, each ending with detach')
    args = p.parse_args()
    args.sdk = SDK
    if args.chain39:
        from oasis40_package import DD, DLL, NEW
        if digest(DD)!=NEW[DLL]:
            raise ValueError('unexpected DD chain')
        if args.decoder == 'dsp' and args.reverse_at:
            # The early stream23 image predates the post-0x4803 revocation
            # recheck. Require the reviewed synthetic image for this pairing.
            if digest(args.ce_build/'i30usb.dll') != '59def1950642593f54547ef5502399a574226e7a08badbc48a0e951d8f1aa541':
                raise ValueError('chain39 rear test requires the reviewed VID24-aware virtual peer build')
        args.sdk = DD.parent
    if (args.snapshot_audit or args.snapshot_reuse) and not (args.independent_dsp and args.reverse_at):
        p.error('snapshot options require independent DSP and reverse')
    if args.independent_dsp and args.decoder != 'dsp':
        p.error('independent DSP requires the DSP decoder')
    if args.repeat < 1 or args.repeat > 1 and (args.reverse_at or args.drop_fence):
        p.error('repeat needs a positive count and a clean detach between sessions')
    if args.reverse_at and (args.decoder != 'dsp' or args.drop_fence or not 3 <= args.reverse_at < args.count):
        p.error('reverse requires DSP, no dropped fence and 3 <= N < count')
    if not 2 <= args.count <= 108000 or not 2 <= args.gop <= 300:
        p.error('count 2..108000 and gop 2..300 required')
    if args.drop_fence and (args.decoder != 'dsp' or not 1 <= args.drop_fence <= args.count):
        p.error('drop requires DSP with at least one subsequent AU')
    args.seconds = args.seconds or args.repeat*(1850+30*args.count)
    args.ticks = args.ticks or args.repeat*(1800+10*args.count)*32768
    args.stream23 = True
    if not __debug__ or min(shutil.disk_usage(d).free for d in (WORK, args.output.absolute().anchor)) < 10*2**30:
        raise RuntimeError('require assertions and space for temporary images')
    from i30_receiver.schema import _pool
    _pool()
    for path in (args.bridge, args.lib, DISK, args.sdk/'i30ddraw.dll'):
        path.resolve(strict=True)
    if digest(IMAGE) != '9a67df9bd7c636897a4ca69274eafba03436b8128f9cabede3ed9e11a602ed5c':
        raise ValueError('unexpected source image')
    inspect_ce_pe.ROM_EVIDENCE = EXPORTS
    v.rom_exports = lambda: inspect_ce_pe.rom_exports(EXPORTS)
    v.load_ce_candidate(args.ce_build)
    abi = json.loads((args.ce_build/'abi.json').read_bytes())['i30usb.dll']
    if abi.get('device_build') or abi.get('vid1_stream23') is not True:
        raise ValueError('requires PC stream23 build')
    args.source = Source(args.count, args.gop)
    print('generated', args.count, 'IDRs', sum(args.source.keys),
          'sha256', sha(b''.join(args.source.units)), flush=True)
    additions = {}
    if args.decoder != 'h264bsd':
        additions['i30sf9.dll'] = pinned(WORK/'accel9-ce/probe3/i30sf9.dll')
    if args.decoder == 'dsp':
        additions['VID23.PC'] = b'PC23'
    if args.check:
        return
    args.output.mkdir(parents=True)
    with TemporaryDirectory(dir=args.output) as work:
        image = Path(work)/'trial.img'
        shutil.copyfile(IMAGE, image)
        before = inventory(IMAGE)
        prefix = '/Application/NAVI/'
        with PyFatFS(str(image), offset=1048576, preserve_case=True) as fs:
            if any(fs.exists(prefix+name) for name in ('i30sf9.dll', 'VID23.PC')):
                raise ValueError('decoder or marker already present')
            for name, data in additions.items():
                fs.writebytes(prefix+name, data)
                before[(prefix+name).casefold()] = sha(data)
        if inventory(image) != before:
            raise ValueError('unexpected image change')
        launch(args, image)


if __name__ == '__main__':
    main()
