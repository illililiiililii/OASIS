"""Read-only call-site observation for the stock .061 uComH_New.exe."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1
from gd13my_arm import instruction
import json
import time

# RVA, original A32 opcode. No message contents, addresses of user data or input.
SITES = {0xea08:'f0402de9', 0xea60:'2bf7ffeb', 0xea70:'3af7ffeb', 0xea74:'f42496e5',
         0xea80:'6ed7ffeb', 0xc760:'70402de9', 0xbc98:'0a7200eb', 0xbc9c:'0100a0e3'}


def watch(base):
    class ObservedDispatch(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for rva, opcode in SITES.items():
                addr = 0x10000 + rva
                self.cpu.hook_add(UC_HOOK_CODE, self.dispatch_site, int.from_bytes(bytes.fromhex(opcode), 'little'), begin=addr, end=addr)

        def poll_devices(self, cpu):
            super().poll_devices(cpu)
            micom = getattr(self, 'micom', None)
            if micom is None:
                return
            uart = micom.uart
            state = (micom.sequence, len(uart.input), uart.total_bytes)
            if state != getattr(self, '_last_cdp', None):
                self._last_cdp = state
                with self.output.with_suffix('.cdp.jsonl').open('a') as log:
                    print(json.dumps(dict(host=time.time(), uart=len(self.uart.output),
                                          state=state)), file=log)

        def dispatch_site(self, cpu, pc, size, opcode):
            # User-mode process VAs overlap. Match both the call and its enclosing path.
            try:
                if size != 4 or instruction(cpu, pc) != opcode or instruction(cpu, 0x1ea70) != 0xebfff73a or instruction(cpu, 0x1ea74) != 0xe59624f4:
                    return
            except Exception:
                return
            row = dict(host=time.time(), uart=len(self.uart.output), pc=hex(pc),
                       lr=hex(cpu.reg_read(UC_ARM_REG_LR)), sp=hex(cpu.reg_read(UC_ARM_REG_SP)),
                       irq=sum(self.irq_counts.values()))
            if pc == 0x1bc98:
                row.update(wm=hex(cpu.reg_read(UC_ARM_REG_R1)), target=bool(cpu.reg_read(UC_ARM_REG_R0)))
            with self.output.with_suffix('.dispatch.jsonl').open('a') as log:
                print(json.dumps(row), file=log)

    return ObservedDispatch
