"""Time PC50 on the disconnected FM and full map route. No phone or saved state."""
from contextlib import ExitStack
from time import perf_counter, process_time
from check89_mediapanel import Station, run
from oasis89_cp import address_registers, scalar_registers, scalar_writes
from oasis89_rgb import Native89
from view_gd13my import configure_fast_scanout
import json
import sys


class Timed(Station):
    optimized = False

    def prep(self):
        super().prep()
        assert self.phone_port is None
        self.timeline = []
        self.since90 = None
        self.awaiting90 = False
        self.started90 = perf_counter()
        self.cpu90 = process_time()

    def run_window(self, seconds):
        with ExitStack() as scope:
            if self.optimized:
                for control in (address_registers, scalar_registers, scalar_writes):
                    scope.enter_context(control(self.cpu))
                self.display._native89 = Native89()
                configure_fast_scanout(self, True).max_entries = 5
            return super().run_window(seconds)

    def record(self, name, pic, tick, action=None):
        # Existing strict station and map masks, dwell and timeouts stay in force.
        now = perf_counter()
        row = dict(name=name, tick=tick, elapsed_s=round(now-self.started90, 4))
        if self.since90 is not None:
            row['prior_input_to_confirm_ms'] = round(1000*(now-self.since90), 2)
        self.timeline.append(row)
        super().record(name, pic, tick, action)
        self.since90 = perf_counter()
        self.awaiting90 = action is not None

    def publish_frame(self):
        previous, current = self.last_frame, self.since90
        super().publish_frame()
        if self.awaiting90 and self.since90 == current and self.last_frame is not previous:
            self.timeline[-1]['next_change_ms'] = round((perf_counter()-current)*1000, 2)
            self.awaiting90 = False

    def conclude(self, stop):
        data = dict(optimized=self.optimized, boot=self.boot_timings,
                    cpu_s=round(process_time()-self.cpu90, 3), lcd=self.lcd_stats, timeline=self.timeline)
        with (self.output.parent/'time90.json').open('x') as f:
            json.dump(data, f, indent=2)
        super().conclude(stop)


class Fast(Timed):
    optimized = True


class Dispatch(Fast):
    from oasis91_dispatch import service_desktop as service_block


if __name__ == '__main__':
    mode, = sys.argv[1:]
    if mode == 'Dispatch':
        from emulate_gd13my import KernelRun
        assert Fast.service_block is KernelRun.service_block and Fast.poll_irq is KernelRun.poll_irq
    run('alone89mapTime90'+mode, candidate=50, trial={'Python':Timed, 'Fast':Fast, 'Dispatch':Dispatch}[mode])
