"""OASIS 90. Accelerate only the host of the existing 42/66/12 CE acceptance run."""
from contextlib import ExitStack
import sys
from check89_guest import Guest, main
from oasis89_cp import address_registers, scalar_registers, scalar_writes


class FastGuest(Guest):
    def run_window(self, seconds):
        with ExitStack() as stack:
            for adapter in (address_registers, scalar_registers, scalar_writes):
                stack.enter_context(adapter(self.cpu))
            return super().run_window(seconds)


if __name__ == '__main__':
    tag, kind, sample = sys.argv[1:]
    if not tag.startswith('mtls89p90') or kind not in ('retire', 'yield', 'inline90', 'fair90') or sample not in ('stages', 'pending'):
        raise ValueError('PC stream test only')
    main(tag, kind, sample, guest=FastGuest)
