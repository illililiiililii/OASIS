"""Timing the existing PC50 menu route. No USB or live guest state."""
from check90_menu import Fast, run
from oasis92_fault import fault_registers
import sys


class Fault(Fast):
    def run_window(self, seconds):
        assert self.phone_port is None
        with fault_registers(self):
            return super().run_window(seconds)


if __name__ == '__main__':
    tag, = sys.argv[1:]
    if not tag.startswith('alone89mapFault92'):
        raise ValueError('fresh offline directory required')
    run(tag, candidate=50, trial=Fault)
