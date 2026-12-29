"""Offline PC50 station, map and settings with a native instruction observer."""
import sys
from check90_menu import Fast, run
from oasis92_fault import fault_registers
from oasis92_walk import Walk


class WalkGuest(Fast):
    def run_window(self, seconds):
        if self.phone_port is not None:
            raise ValueError('standalone PC50 only')
        with fault_registers(self, observer=Walk):
            return super().run_window(seconds)


if __name__ == '__main__':
    tag, = sys.argv[1:]
    if not __debug__ or not tag.startswith('alone89mapWalk92') or not tag.isalnum():
        raise ValueError('fresh PC-only tag required')
    run(tag,candidate=50,trial=WalkGuest)
