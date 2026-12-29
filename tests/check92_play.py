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


class IrqGuest(FaultGuest):
    def run_window(self, seconds):
        from check92_irq import measure
        return measure(self,super().run_window,seconds)


class PinsGuest(FaultGuest):
    def run_window(self, seconds):
        from check92_irq import measure
        return measure(self,super().run_window,seconds,pins=True)


class CombinedGuest(FaultGuest):
    """PC-only. Preserve channel, timer and event order with all three adapters."""
    def run_window(self, seconds):
        from entry92_pc import vector_entry, PIN
        if type(self.phone_port) is not Pending89 or not self.phone_port.paired92:
            raise ValueError('paired offline pilot required')
        with vector_entry(self.cpu) as dispatch:
            report=super().run_window(seconds)
            assert self.cpu._entry92 is dispatch
        self.entry92_pin=PIN
        return report


class SourcesGuest(CombinedGuest):
    def run_window(self, seconds):
        from oasis92_sources import packed_sources, routed_sources
        controller=self.irq_controller
        with packed_sources(controller) as installed:
            result=super().run_window(seconds)
            routed=routed_sources(controller)
            self.source92=dict(installed=sorted(installed),routed=routed)
        return result


class PreferredGuest(SourcesGuest):
    """Keep normal thread priorities and the original CPU mask."""
    def run_window(self, seconds):
        from oasis92_preference import LocalThread, request
        thread=LocalThread()
        before=thread.masks()
        if type(self.phone_port) is not Pending89 or before!=(4095,4095):
            raise ValueError('unrestricted synthetic peer required')
        with request(thread) as selected:
            if not selected:
                raise ValueError('no available performance preference')
            result=super().run_window(seconds)
            assert thread.read()==selected and not thread.read(True)
        assert not thread.read() and thread.masks()==before
        self.preferred92=len(selected)
        return result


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
    guest=CombinedGuest if tag.startswith('mtls89p92videoPendingDrainPairRowsCombined') else FaultGuest
    if tag.startswith('mtls89p92videoPendingDrainPairRowsCombinedSources'):
        guest=SourcesGuest
    if tag.startswith('mtls89p92videoPendingDrainPairRowsCombinedSourcesFast'):
        guest=PreferredGuest
    if tag.startswith('mtls89p92videoPendingDrainPairRowsIrq'):
        guest=IrqGuest
    if tag.startswith('mtls89p92videoPendingDrainPairRowsPins'):
        guest=PinsGuest
    main(tag, mode, 'pending' if tag.startswith('mtls89p92videoPending') else 'stages', guest=guest)
