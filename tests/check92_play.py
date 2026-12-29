"""Exercise the existing 42 / 66 / 12 acceptance route on the isolated PC guest."""
import sys

from check89_guest import Pending89, Pilot, main
from check90_play import FastGuest
from oasis92_fault import fault_registers


class FaultGuest(FastGuest):
    def run_window(self, seconds):
        if type(self.phone_port) not in (Pilot,Pending89):
            raise ValueError('offline pilot required')
        with fault_registers(self):
            return super().run_window(seconds)


if __name__ == '__main__':
    tag, = sys.argv[1:]
    if not tag.startswith(('mtls89p92fault', 'mtls89p92video')):
        raise ValueError('isolated PC stream timing')
    mode = 'prime92' if tag.startswith('mtls89p92videoPendingPrime') else 'retire'
    if tag.startswith('mtls89p92videoPendingGap'):
        mode = 'gap92'
    if tag.startswith('mtls89p92videoPendingColor'):
        mode = 'color92'
    if tag.startswith('mtls89p92videoPendingUY'):
        mode = 'uy92'
    if tag.startswith('mtls89p92videoPendingSync'):
        mode = 'wire'
    if tag.startswith('mtls89p92videoPendingDirect'):
        mode = 'uydirect92'
    if tag.startswith('mtls89p92videoPendingDrain'):
        mode = 'drain92'
    main(tag, mode, 'pending' if tag.startswith('mtls89p92videoPending') else 'stages', guest=FaultGuest)
