"""Passive observer for the RC5 Home AV publisher and NAVI consumer on PC.

Run only as a wrapper around an existing disposable viewer invocation.
No activation, message injection or writes to guest state.
"""
from pathlib import Path
import json
import runpy
import sys
from time import perf_counter
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_CPSR
from gd13my_arm import instruction

# Virtual addresses, two ARM words including the call-return site.
SITES = {
    0xaf3bc: ("owner", 0xe3530000, 0x1a00002e),
    0xaf690: ("getter", 0xe12fff13, 0xe24030b8),
    0xaf694: ("device", 0xe24030b8, 0xe3530003),
    0xaf720: ("band", 0xebfffe4f, 0xe3500000),
    0xaf724: ("valid", 0xe3500000, 0x0a000080),
    0xaf760: ("panel", 0xe2503000, 0xe58d3028),
    0xaf774: ("matched", 0x1affff14, 0xe3570000),
    0xafd18: ("publish", 0xeb000074, 0xe3500000),
    0xafd1c: ("queued", 0xe3500000, 0x0afffda9),
    0xc67fa0: ("map_handle", 0xe2504000, 0x0a000004),
    0xc67fac: ("existing", 0xe35000b7, 0x0a000004),
    0xc67fe0: ("view", 0xe2503000, 0x0afffff2),
    0xc67ffc: ("listener", 0xe3520000, 0x0affffed),
    0xc68018: ("requested", 0xeaffffe7, 0x00c6d25c),
    0xc688b8: ("received", 0xe59f4f70, 0xe5943008),
    0xc68924: ("accepted", 0xe5947030, 0xe5949018),
}


def decode(cpu, pc, read=instruction):
    event, a, b = SITES[pc]
    if read(cpu, pc) != a or read(cpu, pc + 4) != b:
        return None

    def reg(n):
        return cpu.reg_read(UC_ARM_REG_R0 + n)

    row = dict(event=event)
    if event == "getter":
        # OASIS. Record only the stock current-source enum. Resolve the
        # relocated literal rather than assuming the preferred DLL base.
        target = reg(3)
        if not target or target & 3 or target > 0xffff0000:
            return None
        if tuple(read(cpu, target + n) for n in (0, 4, 8)) != (
                0xe59f3004, 0xe5930008, 0xe1a0f00e):
            return None
        obj = read(cpu, target + 12)
        if obj != target + (0x10812c - 0x1011c8):
            return None
        current = read(cpu, obj + 8)
        if current is None:
            return None
        row.update(device_id=current, target=target)
    elif event == "device":
        row["device_id"] = reg(0)
    elif event == "band":
        row["band"] = reg(0)
    elif event in ("publish", "received", "accepted"):
        sample = reg(5 if event == "accepted" else 2)
        controls = reg(3 if event == "publish" else 8)
        row.update(band=(sample >> 16) & 255, source=(controls >> 8) & 7)
    elif event == "matched":
        row["matched"] = bool(cpu.reg_read(UC_ARM_REG_CPSR) & (1 << 30))
    elif event == "existing":
        row["ok"] = reg(0) == 183
    else:
        row["ok"] = bool(reg({"owner": 3, "listener": 2}.get(event, 0)))
    return row


def attach(cpu, emit, read=instruction):
    last = {}

    def on_site(cpu, pc, size, _):
        if size != 4:
            return
        try:
            row = decode(cpu, pc, read)
        except UcError:
            return
        if row is None:
            return
        # Avoid logging every dispatch tick. Keep all PostMessage transitions.
        if pc in (0xaf3bc, 0xaf690, 0xaf694, 0xaf720, 0xaf724, 0xaf760, 0xaf774):
            if last.get(pc) == row:
                return
            if pc == 0xaf760:
                last.pop(0xaf774, None)
            if pc == 0xaf3bc:
                last.clear()
            last[pc] = row
        emit(row)

    for pc in SITES:
        cpu.hook_add(UC_HOOK_CODE, on_site, begin=pc, end=pc)


def instrument(base):
    class Observed(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            trace = Path(self.output).with_suffix(".home14.jsonl")
            self.records14 = 0

            def emit(row):
                if self.records14 >= 2048:
                    return
                self.records14 += 1
                if self.records14 == 2048:
                    row = dict(event="truncated")
                row = dict(row, ticks=self.clock_ticks(), host=perf_counter())
                with trace.open("x" if self.records14 == 1 else "a", encoding="ascii") as log:
                    print(json.dumps(row), file=log)

            emit(dict(event="attached"))
            attach(self.cpu, emit)
    return Observed


if __name__ == "__main__":
    import view_gd13my as viewer
    viewer.WindowedRun = instrument(viewer.WindowedRun)
    adapter = Path(sys.argv.pop(1)).resolve(strict=True)
    sys.path.insert(0, str(adapter.parent))
    sys.argv[0] = str(adapter)
    runpy.run_path(str(adapter), run_name="__main__")
