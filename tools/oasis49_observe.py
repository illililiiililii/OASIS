"""Read-only PC counters. No pointers to audio, images or input coordinates."""
from collections import Counter, deque
from time import monotonic_ns
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R6, UC_ARM_REG_R8

# Reviewed ARM builds, selected only after validating the complete PE hashes.
# Projection loop: after successful receive, R3=channel, R4=type, R6=size.
SITES = {
    '--dev48': (0xaf64, 0x77b8, 0x868c, 0x9b90, 0x9bcc, 0x7910, 0x93b4, 0x9ca0),
    '--dev49': (0xb094, 0x77b4, 0x8688, 0x9c94, 0x9ccc, 0x790c, 0x9498, 0x9da8),
}
CLOCK_LR = 0x3a0c
CLOCK = bytes.fromhex('0c008de8b0f5ffeb4c308fe20c0093e8')
DISPATCH = bytes.fromhex('1c308de2000057e3080293e82448a0e1')


class Monitor:
    def __init__(self, profile):
        self.sites = SITES[profile]
        self.stats = Counter()
        self.run = 0
        self.bound = False
        self.clock = None
        self.loss = None
        self.windows = deque(maxlen=8)

    def stamp(self):
        return (self.clock(), monotonic_ns(), self.stats['music_data'], self.stats['music_bytes'])

    def interval(self, end):
        tick, wall, packets, size = self.stamp()
        start, began, first, offset = self.loss
        return dict(end=end, guest_ticks=tick-start, host_ms=(wall-began)//1000000,
                    music_packets=packets-first, music_bytes=size-offset)

    def report(self):
        return dict(bound=self.bound, counts=dict(self.stats), recent=list(self.windows),
                    pending=self.interval('open') if self.loss is not None else None)

    def mark_loss(self):
        # Start at the first attempt. A retry cannot shorten an outstanding span.
        if self.clock and self.loss is None:
            self.loss = self.stamp()

    def record(self, channel, code, length):
        # Same definition as oasis42_metrics.pcm_run. Guidance and control
        # don't break a run. Other video/music messages always do.
        if channel == 4 and code == 0 and length == 8202:
            self.run += 1
            self.stats['peak_8192_run'] = max(self.run, self.stats['peak_8192_run'])
        elif channel in (3, 4):
            self.run = 0
        if self.loss is not None and channel == 4 and code in (0x8001, 0x8002):
            # A new START closes the old interval without claiming a STOP.
            self.windows.append(self.interval('stop' if code == 0x8002 else 'restart'))
            self.loss = None
        if channel in (3, 4, 6):
            name = {3:'video', 4:'music', 6:'guide'}[channel]
            if code == 0 and length > 10:
                self.stats[name + '_data'] += 1
                self.stats[name + '_bytes'] += length - 10
                if channel == 3 and self.clock and self.stats.get('last_video_stop_tick') is not None:
                    if 'first_data_after_stop_tick' not in self.stats:
                        self.stats['first_data_after_stop_tick'] = self.clock()
            elif channel == 3 and code == 0x8001:
                self.stats['video_start'] += 1
                if self.clock:
                    self.stats['last_video_start_tick'] = self.clock()
            elif channel == 3 and code == 1:
                self.stats['video_codec'] += 1
            elif code == 0x8002:
                self.stats[name + '_stop'] += 1
                if channel == 3:
                    # Take the boundary at dispatch, between periodic polls.
                    self.stats['data_at_last_video_stop'] = self.stats['video_data']
                    if self.clock:
                        self.stats['last_video_stop_tick'] = self.clock()
                        self.stats.pop('first_data_after_stop_tick', None)
        elif channel == 0 and code in (11, 12, 15, 16, 18):
            key = {11:'peer_ping', 12:'peer_pong', 15:'peer_goodbye',
                   16:'peer_goodbye_reply', 18:'focus_requests'}[code]
            self.stats[key] += 1

    def install(self, cpu, lr, read):
        if self.bound or lr & 4095 != CLOCK_LR & 4095 or lr < CLOCK_LR:
            return
        base = lr - CLOCK_LR
        if read(lr - 8, len(CLOCK)) != CLOCK:
            return
        if read(base + self.sites[0] - 16, len(DISPATCH)) != DISPATCH:
            return
        # ARM EABI R0 is the result immediately after submit_pcm or wire->send.
        names=('message','touch_attempt','loss_attempt','mix_attempt','pcm_result','touch_result',
               'video_credit','audio_credit')
        for name, offset in zip(names, self.sites):
            pc = base + offset
            cpu.hook_add(UC_HOOK_CODE, self.event, name, begin=pc, end=pc)
        self.bound = True

    def event(self, cpu, pc, size, name):
        if name == 'message':
            self.record(cpu.reg_read(UC_ARM_REG_R3),cpu.reg_read(UC_ARM_REG_R4),
                        cpu.reg_read(UC_ARM_REG_R6))
        elif name in ('video_credit','audio_credit'):
            # Return from wire->send, not proof of reception at the phone.
            # R8 is the callee-preserved channel at both audio call sites.
            channel='video' if name=='video_credit' else {4:'music',6:'guide'}.get(
                cpu.reg_read(UC_ARM_REG_R8),'unknown')
            suffix='_ack_sent' if cpu.reg_read(UC_ARM_REG_R0)==1 else '_ack_failed'
            self.stats[channel+suffix] += 1
        elif name == 'pcm_result':
            result=cpu.reg_read(UC_ARM_REG_R0)
            self.stats[{0:'pcm_queued',33:'pcm_busy'}.get(result,'pcm_error')] += 1
        elif name == 'touch_result':
            if cpu.reg_read(UC_ARM_REG_R0):
                action=cpu.reg_read(UC_ARM_REG_R6)
                self.stats[{2:'touch_down',3:'touch_up',4:'touch_move'}.get(action,'touch_unknown')] += 1
            else:
                self.stats['touch_failed'] += 1
        else:
            self.stats[name] += 1
            if name == 'loss_attempt':
                self.mark_loss()


def attach_playback(m,timer_hz):
    # Reuse the .061 model from oasis42_phone. Counters only, no audio files.
    from gd13my_guest_audio import GuestWaveTap, MCBSP_RATE
    counters=m.monitor.stats

    class Wave:
        def __init__(self):
            self.handles=set()

        def open_stream(self,h,device,fmt,bits):
            self.handles.add(h)

        def has_stream(self,h):
            return h in self.handles

        def control(self,device,h,msg,value):
            if msg==6:self.handles.discard(h)

        def unsupported_format(self):
            counters['wave_unsupported']+=1

        def push(self,h,data):
            if m.first and any(data):counters['wave_nonzero']+=1

    def receive(port,data):
        if m.first and any(data):
            counters['dma_nonzero_block_bytes_'+str(port)]+=len(data)

    if m.dma.playback_clock is not None:
        raise ValueError("playback clock already configured")
    m.wave_counter=GuestWaveTap(m,Wave())
    m.dma.playback_sink=receive
    m.dma.playback_clock=(timer_hz,MCBSP_RATE)
    print('PC McBSP clock',MCBSP_RATE,flush=True)
