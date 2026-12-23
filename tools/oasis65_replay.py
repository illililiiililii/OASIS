"""PC-only replay of the 64 settings incident against isolated CE disks."""
import json
import sys
from pathlib import Path
from time import monotonic, process_time
from zlib import crc32

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'docs/research/gd13my-hardware-acceleration/oasis64/ce.json'


def schedule(stock=False, source='tab64f'):
    # Stock has no OASIS panel. Keep the two stock settings visits, done,
    # rear, clear and stock map volume tap at identical guest deadlines.
    if source=='chime66':
        # Preserve the shortcut write, restore and camera assertions.
        seq=schedule(False,'idle65')
        extra=[(21689406+delta,'tap '+op) for delta,op in (
            (300000,'621 436'),(600000,'621 436'),
            *((900000+28000*i,'615 244') for i in range(7)),
            (1400000,'493 166'),(1700000,'490 223'),(2000000,'690 223'),
            (2300000,'481 273'),(2600000,'500 332'),(2900000,'492 384'),
            (3200000,'690 277'),(3500000,'704 32'),
            *((3800000+28000*i,'615 244') for i in range(7)))]
        # One physical tap outside artwork, inside the new lower touch margin.
        seq[36]=(seq[36][0],'tap 778 461')
        # The preview runs on a separate worker. Leave the panel open after
        # each preview instead of using Back while the second is playing.
        extra=[(t+500000*(i>=12)+500000*(i>=16),op) for i,(t,op) in enumerate(extra)]
        return seq[:7]+extra+[(t+5100000,op) for t,op in seq[7:]]
    if source=='original66':
        if stock: raise ValueError('the stock system has no shortcut backup')
        # No inserted rear touches or post-release tap to wake a stalled guest.
        return [(tick,op) for tick,op in json.loads(EVIDENCE.read_text(encoding='utf8'))['tab64f']['actions']]
    if source=='idle65':
        # Same two owner changes, followed by a legitimate operator request
        # and a third camera cycle. No forced wake or synthetic timer IRQ.
        return schedule(False, 'back65')[:-3] + [
            (42636914,'tap 715 415'),(44036914,'tap 140 33'),
            (45436914,'rear'),(46636914,'clear'),(49336914,'end')]
    if source=='back65':
        # Keep the native save/restore. Preempt immediately after Done,
        # then preempt the restored Home with a touch over its shortcut.
        rows = schedule(False, 'tab64g')
        return [(t,op) for t,op in rows if t<=33436914] + [
            (33476914,'rear'),(33996914,'tap 140 33'),(34836914,'clear'),
            (37536914,'tap 140 33'), (39136914,'rear'),
            (39636914,'tap 715 415'), (40336914,'clear'),
            (42636914,'tap 715 415'), (44036914,'tap 140 33'),(45436914,'end')]
    rows = json.loads(EVIDENCE.read_text(encoding='utf8'))[source]['actions']
    actions = []
    for ticks, op in rows:
        if op == 'end':
            break
        if stock and op not in ('menu', 'tap 401 144', 'tap 673 103', 'tap 720 436', 'rear', 'clear'):
            continue
        if stock and op == 'tap 673 103':
            op = 'tap 580 103'
        actions.append((ticks, op))
        if op == 'rear':
            actions.append((ticks + 320000, 'tap 140 33'))
        if op == 'clear':
            break
    if source == 'tab64g' and not stock:
        actions.extend((t, op) for t, op in rows if t > ticks)
    else:
        actions.extend([(ticks + 2600000, 'tap 300 443' if stock else 'tap 245 445'),
                        (ticks + 5300000, 'end')])
    return actions


def observed(base, stock, source):
    from observe_ce_dispatch import watch
    from unicorn.arm_const import UC_ARM_REG_PC
    # Chime exercise needs the actual UI, not ARM dispatch instrumentation.
    class Trial(base if source=='chime66' else watch(base, nav56=True)):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            self.plan = schedule(stock, source)
            if source=='chime66':
                # Offline Home does not attach the .061 audio sink used by AA.
                # Drive the real guest wave headers with the existing SDMA model.
                from gd13my_guest_audio import MCBSP_RATE
                from oasis54_home import v
                if self.dma.playback_clock is not None or self.dma.playback_sink is not None:
                    raise ValueError('another sink already owns playback')
                self.audio_bytes66=0
                def count66(port,data):
                    if any(data):
                        self.audio_bytes66+=len(data)
                self.dma.playback_clock=(v.GUEST_TICKS_PER_SECOND,MCBSP_RATE)
                self.dma.playback_sink=count66
            self.sequence65 = 0
            self.start65 = monotonic()
            self.prev65 = None
            self.at65 = 0
            from collections import deque
            self.timer_writes65 = deque(maxlen=16)
            timer = self.irq_controller.sources[37]
            write = timer.write
            def record(offset,size,value):
                if offset in (0x18,0x1c,0x24,0x28,0x30,0x38):
                    self.timer_writes65.append((self.clock_ticks(),hex(self.cpu.reg_read(UC_ARM_REG_PC)),
                        hex(offset),value,timer.counter(),timer.previous,timer.read(0x38,4),timer.data[0x18]))
                if offset == 0x38:
                    _, pc, _, _, count, _, old, status = self.timer_writes65[-1]
                write(offset,size,value)
                if offset == 0x38 and count == value and old != value:
                    print('match65', self.clock_ticks(), pc, old, value, status,
                          timer.data[0x18], self.irq_counts[37], flush=True)
            timer.write = record

        def run_window(self, seconds):
            # Host-only capture budget for slow read-only instruction hooks.
            result = super().run_window(2 * seconds)
            if source=='chime66':
                print('preview66', [self.uart.output.count(b'O66 '+m) for m in (b'done',b'stopped',b'outstanding',b'open',b'write',b'cancel',b'timeout')])
            if self.plan or not self.closing.is_set() or result['stop'] != 'guest_stopped':
                raise RuntimeError('incomplete settings replay')
            return result

        def timer65(self):
            ic = self.irq_controller
            tm = ic.sources[37]
            # Read latches, never pending(), which can consume a match.
            return dict(irq37=self.irq_counts[37], route=ic.routes_irq(37),
                        current=ic.active, counter=tm.counter(), distance=tm.ticks_to_match(),
                        registers=[tm.read(a,4) for a in (0x18,0x1c,0x24,0x38)])

        def service_idle_touch(self, timeout):
            if self.plan and self.clock_ticks() != getattr(self,'last_idle65',None):
                self.last_idle65 = self.clock_ticks()
                print('idle65', self.last_idle65, self.timer65(), self.plan[0], flush=True)
                print('writes65',list(self.timer_writes65),flush=True)
                if source in ('idle65','chime66') and self.sequence65>=33 and (self.plan[0][1].startswith('tap ') or self.plan[0][1]=='rear'):
                    self.issue65()
            return super().service_idle_touch(timeout)

        def issue65(self):
            p = self.output.parent / 'input'
            if p.exists(): return
            deadline, op = self.plan.pop(0)
            self.sequence65 += 1
            self.save('before%02d' % self.sequence65)
            print('target65', deadline, self.clock_ticks(), round(monotonic()-self.start65,3),flush=True)
            p.write_text(op, encoding='ascii')

        def operator_input(self):
            tick = self.clock_ticks()
            p = self.output.parent / 'input'
            if source=='chime66':
                marks=tuple(self.uart.output.count(b'O66 '+m) for m in
                            (b'done',b'stopped',b'outstanding',b'open',b'write',b'cancel',b'timeout'))
                if marks!=getattr(self,'marks66',None):
                    print('sound',tick,marks,self.audio_bytes66,flush=True)
                    self.marks66=marks
            if self.plan and tick >= self.plan[0][0] and not p.exists():
                self.issue65()
            super().operator_input()

        def save(self, name):
            super().save(name)
            if source=='chime66' or name != 'lcd' or self.clock_ticks() < 16000000:
                return
            p = self.output.parent / 'lcd.png'
            if not p.exists():
                return
            d = self.display
            planes = [list(reg[:4]) if reg else [] for reg in (d.active, d.video, *d.uyvy)]
            tick = self.clock_ticks()
            state = (crc32(p.read_bytes()), planes, self.sequence65, self.rear_camera.started is not None)
            if self.prev65 == state and tick < self.at65 + 300000:
                return
            self.prev65, self.at65 = state, tick
            nav = self.nav56
            waits = [(tid, hex(lr), k, tick-t, duration) for (tid,lr,_),(t,k,duration)
                     in nav.inflight.items() if tick-t >= 32768 and k != 'sleep']
            row = dict(t=tick, host=round(monotonic()-self.start65,3), cpu=round(process_time(),3),
                       pc=hex(self.cpu.reg_read(UC_ARM_REG_PC)), jobs=dict(nav.counts),
                       waits=waits[-24:], screen=state, frames=self.rear_camera.frames,
                       timer=self.timer65(), irq=sum(self.irq_counts.values()), micom=self.micom.sequence,
                       pending=len(self.micom.uart.input), uart=len(self.uart.output))
            with self.output.with_suffix('.timeline').open('a') as f:
                print(json.dumps(row), file=f)
    return Trial


def main():
    if not __debug__ or len(sys.argv) != 4 or sys.argv[1] not in ('stock','63','64','65') or sys.argv[2] not in ('tab64f','tab64g','back65','idle65','original66','chime66'):
        raise ValueError('choose stock/63/64/65, tab64f/g, fresh tag')
    _, profile, source, tag = sys.argv
    if source in ('back65','idle65','chime66') and profile!='65':
        raise ValueError('back65 needs the return candidate')
    import oasis54_home as home
    import oasis47_phone as phone
    stock = profile == 'stock'
    home.Home = observed(home.Home, stock, source)
    if stock:
        # No OASIS boot or injected code. Reuse virtual rear LCD validation.
        sys.argv[1:] = ['--backup64', tag]
        home.main(tag, False, stock59=True, stock65=True)
    else:
        sys.argv[1:] = ['--backup64' if profile=='65' else '--backup'+profile, tag]
        phone.main(audio50='claim56', offline55=tag, map65=3 if source=='chime66' else 2 if source in ('back65','idle65') else profile=='65')
        if profile=='65' and source not in ('tab64f','original66','chime66'):
            from oasis65_compare import surfaces
            print('lcd65',surfaces(ROOT.parent/'Workspace/astra62'/tag,source))


if __name__ == '__main__':
    main()
