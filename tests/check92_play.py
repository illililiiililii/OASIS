"""Exercise the existing 42 / 66 / 12 acceptance route on the isolated PC guest."""
import sys

from check89_guest import Pilot, main
from check90_play import FastGuest
from oasis92_fault import fault_registers


class FaultGuest(FastGuest):
    def run_window(self, seconds):
        if type(self.phone_port) is not Pilot:
            raise ValueError('offline pilot required')
        with fault_registers(self):
            return super().run_window(seconds)


if __name__ == '__main__':
    tag, = sys.argv[1:]
    if not tag.startswith('mtls89p92fault'):
        raise ValueError('isolated PC stream timing')
    main(tag, 'retire', 'stages', guest=FaultGuest)
