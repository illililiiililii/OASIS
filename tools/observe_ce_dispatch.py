"""Read-only call-site observation for the stock .061 uComH_New.exe."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1
from gd13my_arm import instruction
import json
import time

# RVA, original A32 opcode. No message contents, addresses of user data or input.
SITES = {0xea08:'f0402de9', 0xea60:'2bf7ffeb', 0xea70:'3af7ffeb', 0xea74:'f42496e5',
         0xea80:'6ed7ffeb', 0xc760:'70402de9', 0xbc98:'0a7200eb', 0xbc9c:'0100a0e3'}


# This word is compared with CS +4 by .061 COREDLL!EnterCriticalSection.
# Keep unreadable owners unknown. Do not identify them by SP or process name.
def owner_token(cpu):
    try:
        token = instruction(cpu, 0xffffc808)
    except Exception:
        return None
    return hex(token) if token else None


RECEIVER = {0x208a4:0xe92d47f0, 0x208c8:0xe1b0a000, 0x20940:0xe1a0f007, 0x20944:0xe35900e0}


def watch(base,*,nav56=False):
    class ObservedDispatch(base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.window_numbers = {}
            self.route56 = {}
            # .061 successful route lookup returns the HWND from item+0x38.
            self.cpu.hook_add(UC_HOOK_CODE, self.route_site, begin=0x15eac, end=0x15eac)
            if nav56:
                from observe_navi56 import Navigator
                self.nav56=Navigator(self)
            for rva, opcode in SITES.items():
                addr = 0x10000 + rva
                self.cpu.hook_add(UC_HOOK_CODE, self.dispatch_site, int.from_bytes(bytes.fromhex(opcode), 'little'), begin=addr, end=addr)

            for addr, opcode in RECEIVER.items():
                self.cpu.hook_add(UC_HOOK_CODE, self.receiver_site, opcode, begin=addr, end=addr)

        def route_site(self,cpu,pc,size,_):
            if (size == 4 and instruction(cpu,pc)==0xe8bd8070 and
                    instruction(cpu,pc-4)==0xe5920038 and instruction(cpu,0x1bc98)==0xeb00720a):
                handle=cpu.reg_read(UC_ARM_REG_R0)
                if handle:
                    self.route56[handle]=cpu.reg_read(UC_ARM_REG_R1)

        def receiver_site(self, cpu, pc, size, opcode):
            try:
                if instruction(cpu, pc) != opcode or any(instruction(cpu, a) != op for a, op in RECEIVER.items()):
                    return
            except Exception:
                return
            row = dict(host=time.time(), ticks=self.clock_ticks(), uart=len(self.uart.output), pc=hex(pc),
                       owner=owner_token(cpu), sp=hex(cpu.reg_read(UC_ARM_REG_SP)),
                       irq=sum(self.irq_counts.values()))
            if pc == 0x208c8:
                row['protocol_available'] = bool(cpu.reg_read(UC_ARM_REG_R0))
            with self.output.with_suffix('.receiver.jsonl').open('a') as log:
                print(json.dumps(row), file=log)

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
            row = dict(host=time.time(), ticks=self.clock_ticks(), uart=len(self.uart.output), pc=hex(pc),
                       owner=owner_token(cpu), lr=hex(cpu.reg_read(UC_ARM_REG_LR)), sp=hex(cpu.reg_read(UC_ARM_REG_SP)),
                       irq=sum(self.irq_counts.values()))
            if pc == 0x1bc98:
                hwnd=cpu.reg_read(UC_ARM_REG_R0)
                row['route56']=self.route56.get(hwnd)
                # push {r4,lr}; sub sp,sp,#12. Never read the copied message.
                caller=instruction(cpu,cpu.reg_read(UC_ARM_REG_SP)+16)
                if caller and 0x10000 <= caller < 0x40000:
                    row['caller56']=hex(caller)
                row['window']=self.window_numbers.setdefault(hwnd,len(self.window_numbers))
                row.update(wm=hex(cpu.reg_read(UC_ARM_REG_R1)), target=bool(cpu.reg_read(UC_ARM_REG_R0)))
            with self.output.with_suffix('.dispatch.jsonl').open('a') as log:
                print(json.dumps(row), file=log)

    return ObservedDispatch
