"""Resolve sampled guest block PCs while their address space is still active."""
from collections import Counter
from ctypes import CFUNCTYPE, c_int, c_uint32, c_uint64

from gd13my_arm import translate


class BlockSampler:
    def __init__(self, library, cpu, locate, stride=2048, translator=translate):
        self.library, self.cpu, self.locate = library, cpu, locate
        self.stride, self.translator = stride, translator
        self.rows, self.errors = [], 0
        callback_type = CFUNCTYPE(None, c_uint64, c_uint32, c_uint64)
        self.callback = callback_type(self._sample)
        configure = library.oasis_block_sample_configure
        configure.argtypes, configure.restype = (callback_type, c_uint64), c_int
        library.oasis_block_sample_enable.argtypes = (c_int,)
        library.oasis_block_sample_eligible.restype = c_uint64
        library.oasis_block_sample_count.restype = c_uint64
        if not configure(self.callback, stride):
            raise ValueError('block sampler configuration failed')

    def _sample(self, address, size, units):
        try:
            mapping = self.translator(self.cpu, address)
            module = self.locate(mapping.physical) if mapping and mapping.physical is not None else None
            self.rows.append({'pc': hex(address), 'size': size, 'units': units, 'module': module})
        except Exception:
            self.errors += 1

    def enable(self, value=True):
        self.library.oasis_block_sample_enable(int(value))

    def report(self):
        modules = Counter(row['module']['name'] if row['module'] else '<unresolved>' for row in self.rows)
        return {'stride': self.stride, 'eligible': self.library.oasis_block_sample_eligible(),
                'attempts': self.library.oasis_block_sample_count(), 'errors': self.errors,
                'module_counts': dict(modules), 'samples': self.rows}
