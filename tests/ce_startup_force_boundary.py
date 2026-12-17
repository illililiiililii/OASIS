"""Pinned stock ARM startup; GPIO/partition APIs are RAM stubs, never disk IO."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack, unpack

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR
from ce_recovery_startup9 import module, INVALID, RETURN, PARTS, EXE, STAGE, MARKER, SHELL


def run(parts, targets, *, part_ok=False, gpio='one', staged=False, loader=False, copy_fails=False):
    vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    vm.mem_map(0x11000, 0x2000, UC_PROT_READ | UC_PROT_EXEC)
    vm.mem_map(0x13000, 0x2000)
    vm.mem_map(0x20000, 0x10000)
    vm.reg_write(UC_ARM_REG_SP, 0x30000)
    vm.reg_write(UC_ARM_REG_LR, RETURN)
    for rva, data, flags, runtime in parts:
        assert runtime == 0x10000 + rva
        vm.mem_write(runtime, data)
    events, active = [], set()
    error = 0

    def word(addr):
        return unpack('<I', vm.mem_read(addr, 4))[0]

    def wide(addr):
        raw = bytes(vm.mem_read(addr, 128)).decode('utf-16-le', errors='strict')
        assert '\0' in raw
        return raw.split('\0', 1)[0]

    def hook(cpu, pc, size, _):
        nonlocal error
        if pc not in targets and pc not in (0x11958, 0x12250, 0x12430):
            assert 0x11894 <= pc <= 0x11f80, hex(pc)
            return
        api = targets.get(pc)
        a, b, c = [cpu.reg_read(UC_ARM_REG_R0 + i) for i in range(3)]
        sp, lr = cpu.reg_read(UC_ARM_REG_SP), cpu.reg_read(UC_ARM_REG_LR)
        result = 1
        if pc == 0x11958:  # calibration ready, deliberately isolated
            events.append(['calib_stub', 1])
        elif pc == 0x12250:
            pass
        elif pc == 0x12430:
            assert b == 0 and c in (0x124, 0x3c)
            cpu.mem_write(a, bytes(c))
        elif api == 'GetFileAttributesW':
            assert wide(a).casefold().endswith('writable.cgf')
            result, error = INVALID, 2
        elif api == 'OpenStore':
            assert wide(a) == 'DSK1:'
            result = 51; active.add(result)
        elif api == 'OpenPartition':
            assert a == 51 and wide(b) in PARTS
            part = wide(b)
            result, error = (52, 0) if part_ok else (INVALID, 2)
            if result != INVALID: active.add(result)
            events.append(['open_partition', part, result != INVALID])
        elif api == 'GetPartitionInfo':
            assert a == 52 and word(b) == 0x128
            cpu.mem_write(b + 0x120, pack('<I', 0x10))
        elif api == 'SetPartitionAttributes':
            assert a == 52 and b == 0x12 and lr == 0x11c74
            events.append(['stop_before_attribute_write', hex(lr - 4), hex(b)])
            cpu.emu_stop(); return
        elif api == 'CreateFileW':
            name = wide(a).casefold()
            if name == 'gio1:':
                result, error = (INVALID, 2) if gpio == 'open_fail' else (61, 0)
                if result != INVALID: active.add(result)
                events.append(['gpio_open', gpio != 'open_fail'])
            else:
                assert name in (MARKER, STAGE)
                result, error = (71, 0) if staged else (INVALID, 2)
                if result != INVALID: active.add(result)
                events.append(['file', name, staged])
        elif api == 'DeviceIoControl':
            assert a == 61 and b == 0x220c0c and word(sp + 4) == 4
            assert word(c) == 2
            result = int(gpio != 'ioctl_fail')
            if result: cpu.mem_write(word(sp), pack('<I', int(gpio == 'one')))
            events.append(['gpio_ioctl', result, int(gpio == 'one') if result else None])
        elif api == 'CloseHandle':
            if a != INVALID: active.remove(a)
        elif api == 'GetLastError':
            result = error
        elif api == 'DeleteFileW':
            assert wide(a).casefold() == EXE and lr == 0x11ae4
            events.append(['stop_before_delete', hex(lr - 4)])
            cpu.emu_stop(); return
        elif api == 'CopyFileW':
            assert wide(a).casefold() in (r'\diskb\avnrecovery.exe', r'\diska\avnrecovery.exe')
            assert wide(b).casefold() == r'\temp\avnrecovery.exe'
            assert lr in (0x11d3c, 0x11d68)
            events.append(['copy', wide(a).casefold(), 'failed' if copy_fails else 'stop_before_write', hex(lr - 4)])
            if not copy_fails: cpu.emu_stop(); return
            result, error = 0, 2
        elif api == 'CreateProcessW':
            assert wide(a).casefold() == EXE
            events.append(['loader', loader]); result, error = int(loader), 0 if loader else 2
        elif api == 'ShellExecuteEx':
            path = wide(word(a + 16)).casefold()
            events.append(['shell', path]); assert path == SHELL
        elif api == 'Sleep':
            assert a == 2000; events.append(['sleep_request_ms', a])
        elif api != 'NKDbgPrintfW':
            raise AssertionError((hex(pc), api))
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, lr)

    vm.hook_add(UC_HOOK_CODE, hook)
    vm.emu_start(0x11cf8, RETURN, count=3000)
    pc = vm.reg_read(UC_ARM_REG_PC)
    if not any(e[0].startswith('stop_before') or e[0] == 'copy' and e[2] == 'stop_before_write' for e in events):
        assert pc == RETURN and not active, (hex(pc), active, events)
    return {'pc': hex(pc), 'events': events}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('kernel', type=Path)
    path = parser.parse_args().kernel
    parts, targets = module(path)
    cases = {
        'partition_success_first_write': dict(part_ok=True),
        'partition_fail_gpio_one_before_copy': dict(gpio='one'),
        'partition_fail_gpio_one_copy_fail': dict(gpio='one', copy_fails=True),
        'partition_fail_gpio_zero_staged_before_delete': dict(gpio='zero', staged=True),
        'partition_fail_gpio_zero_loader_fail': dict(gpio='zero'),
        'partition_fail_gpio_open_fail_loader_ok': dict(gpio='open_fail', loader=True),
        'partition_fail_gpio_ioctl_fail_loader_ok': dict(gpio='ioctl_fail', loader=True),
    }
    result = {key: run(parts, targets, **value) for key, value in cases.items()}
    events = lambda k: result[k]['events']
    assert events('partition_success_first_write')[-1][0] == 'stop_before_attribute_write'
    assert events('partition_fail_gpio_one_before_copy')[-1][0] == 'copy'
    assert events('partition_fail_gpio_one_copy_fail')[-1] == ['shell', SHELL]
    assert events('partition_fail_gpio_zero_staged_before_delete')[-1][0] == 'stop_before_delete'
    assert events('partition_fail_gpio_zero_loader_fail')[-1] == ['shell', SHELL]
    for name in ('partition_fail_gpio_open_fail_loader_ok', 'partition_fail_gpio_ioctl_fail_loader_ok'):
        assert events(name)[-1] == ['loader', True]
    print(json.dumps({'kernel_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                      'cases': result}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
