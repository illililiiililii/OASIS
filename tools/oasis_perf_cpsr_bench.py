"""Compare actual Unicorn CPSR read APIs; no WinCE, guest image or hardware."""
import ctypes
import json
import statistics
import time

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_CPSR
from unicorn.unicorn_py3.unicorn import uclib


def main():
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    value = cpu._select_reg_class(UC_ARM_REG_CPSR)()
    ptr = ctypes.byref(value)
    read = uclib.uc_reg_read
    handle = cpu._uch
    reg = UC_ARM_REG_CPSR

    def direct():
        status = read(handle, reg, ptr)
        if status:
            raise UcError(status, reg)
        return value.value

    cases = (0x10, 0x13, 0x53, 0x93, 0xd3, 0x20000013, 0xa00000d3)
    observed = []
    for requested in cases:
        cpu.reg_write(reg, requested)
        expected = cpu.reg_read(reg)
        actual = direct()
        if actual != expected:
            raise AssertionError((requested, expected, actual))
        observed.append({'requested': hex(requested), 'actual': hex(actual)})
    runs = []
    for _ in range(3):
        row = {}
        for name, fn in (('wrapper', lambda: cpu.reg_read(reg)), ('direct', direct)):
            start = time.perf_counter()
            for _ in range(50000):
                fn()
            row[name + '_s'] = time.perf_counter() - start
        runs.append(row)
    print(json.dumps({'scope': 'actual Unicorn API microbenchmark; no guest or IRQ timing',
                      'cases': observed, 'reads_per_trial': 50000, 'runs': runs,
                      'median_wrapper_s': statistics.median(x['wrapper_s'] for x in runs),
                      'median_direct_s': statistics.median(x['direct_s'] for x in runs)}, indent=2))


if __name__ == '__main__':
    main()
