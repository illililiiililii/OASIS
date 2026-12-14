"""Pinned .061 AutoStartUp ARM storage fault matrix. RAM-only API requests, never a disk."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from struct import pack, unpack
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_LR

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from accel_inventory import xip, tables, calls
from gd13my_recovery_preflight import ROM_SHA256
from phase1_rom import inspect_rom

INVALID = 0xffffffff
RETURN = 0x40000
EXE = r'\diska\application\ucomh_new.exe'
STAGE = r'\diska\application\ucomh_new.up'
MARKER = r'\diska\install.a'
SHELL = r'\windows\explorer.exe'
RECOVERY = r'\temp\avnrecovery.exe'
PARTS = ('Part00', 'Part02')
SETTINGS = ('ok', 'open', 'query', 'set')


def module(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError('Wrong ROM')
    toc, read = inspect_rom(data, include_reader=True)
    modules = {r['name'].lower():r for r in toc['contents'] if r['kind']=='module'}
    core = tables(*xip(modules['coredll.dll'], read)[1:])[0]
    base, parts, dirs = xip(modules['autostartup.exe'], read)
    imports = tables(parts, dirs)[1]
    _, thunks = calls(parts, base, imports)
    targets = {base+r:core[imports[q][1]][1] for r,q in thunks.items()
               if imports[q][0].lower() == 'coredll.dll'}
    assert targets[0x12050] == 'SetPartitionAttributes' and targets[0x12060] == 'GetPartitionInfo'
    return parts, targets


def boot(module_data, files, faults=('ok','ok'), store=True, *, forced=False,
         shell_fails=False, delete_fails=False, move_fails=False, cut_after_delete=False):
    parts, targets = module_data
    vm = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    vm.mem_map(0x11000, 0x2000, UC_PROT_READ | UC_PROT_EXEC)
    vm.mem_map(0x13000, 0x2000)
    vm.mem_map(0x20000, 0x10000)
    vm.reg_write(UC_ARM_REG_SP, 0x30000)
    vm.reg_write(UC_ARM_REG_LR, RETURN)
    for rva, data, flags, runtime in parts:
        assert runtime == 0x10000+rva
        vm.mem_write(runtime, data)
    active = set()
    events = []
    error = 0

    def word(p):
        return unpack('<I', vm.mem_read(p,4))[0]

    def wide(p):
        text = bytes(vm.mem_read(p,128)).decode('utf-16-le',errors='replace')
        assert '\0' in text
        return text.split('\0',1)[0]

    def add(handle):
        assert handle not in active
        active.add(handle)
        return handle

    def hook(cpu, pc, size, _):
        nonlocal error
        if pc in (0x11d0c,0x11eb4):
            assert not active
        if pc not in targets and pc not in (0x11894,0x11958,0x12430,0x12250):
            assert 0x11a18 <= pc <= 0x11f80, hex(pc)
            return
        api = targets.get(pc)
        a,b,c = [cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        sp = cpu.reg_read(UC_ARM_REG_SP)
        result = 1
        if pc == 0x11894:
            result = int(forced)
            events.append(['decision',result])
        elif pc == 0x11958:  # Calibration complete
            pass
        elif pc == 0x12250:  # stack cookie
            pass
        elif pc == 0x12430:
            assert b == 0 and c in (0x124,0x3c)
            cpu.mem_write(a,bytes(c))
        elif api == 'GetFileAttributesW':
            assert wide(a).casefold().endswith('writable.cgf')
            result, error = INVALID, 2
        elif api == 'OpenStore':
            assert wide(a) == 'DSK1:'
            result, error = (add(51),0) if store else (INVALID,2)
            events.append(['store',store])
        elif api == 'OpenPartition':
            assert a == 51 and a in active
            index = PARTS.index(wide(b))
            result, error = (INVALID,2) if faults[index]=='open' else (add(52+index),0)
            events.append(['open',index,result!=INVALID])
        elif api == 'GetPartitionInfo':
            assert a in active and word(b) == 0x128 and not any(cpu.mem_read(b+4,0x124))
            i = a-52
            result = int(faults[i] != 'query')
            if result:
                cpu.mem_write(b+0x120,pack('<I',(0x10,0x82)[i]))
            error = 0 if result else 5
            events.append(['query',i,result])
        elif api == 'SetPartitionAttributes':
            i = a-52
            assert a in active and b == (0x12,0x82)[i]
            result = int(faults[i] != 'set')
            error = 0 if result else 5
            events.append(['set',i,b,result])
        elif api == 'CloseHandle':
            active.remove(a)
        elif api == 'GetLastError':
            result = error
        elif api == 'CreateFileW':
            name = wide(a).casefold()
            assert name in (STAGE, MARKER) and b == 0x80000000 and c == 0 and word(sp)==3
            result, error = (add(71),0) if name in files else (INVALID,2)
            events.append(['read',name,result!=INVALID])
        elif api == 'DeleteFileW':
            assert wide(a).casefold() == EXE
            error = 5 if delete_fails else (0 if EXE in files else 2)
            result = int(not error)
            if result:
                del files[EXE]
            events.append(['delete',error])
            if cut_after_delete:
                assert result and not active
                cpu.emu_stop()
                return
        elif api == 'MoveFileW':
            assert wide(a).casefold()==STAGE and wide(b).casefold()==EXE and STAGE in files
            error = 5 if move_fails else (183 if EXE in files else 0)
            result = int(not error)
            if result:
                files[EXE] = files.pop(STAGE)
            events.append(['move',error])
        elif api == 'CreateProcessW':
            assert wide(a).casefold()==EXE
            error = 2 if EXE not in files else (193 if files[EXE]=='partial' else 0)
            result = int(not error)
            events.append(['loader',files.get(EXE),error])
        elif api == 'CopyFileW':
            assert forced and wide(a).casefold()==r'\diskb\avnrecovery.exe' and wide(b).casefold()==RECOVERY
            events.append(['copy_request'])
        elif api == 'ShellExecuteEx':
            path = wide(word(a+16)).casefold()
            assert path in (SHELL,RECOVERY)
            result = int(not shell_fails)
            error = 0 if result else 5
            events.append(['shell',path,result])
        elif api == 'Sleep':
            assert forced and a==2000
        elif api != 'NKDbgPrintfW':
            raise AssertionError((hex(pc),api))
        cpu.reg_write(UC_ARM_REG_R0,result)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))

    vm.hook_add(UC_HOOK_CODE,hook)
    vm.emu_start(0x11cf8,RETURN,count=2000)
    assert not active
    if cut_after_delete:
        assert vm.reg_read(UC_ARM_REG_PC)==0x12030
    else:
        assert vm.reg_read(UC_ARM_REG_PC)==RETURN
        assert vm.reg_read(UC_ARM_REG_SP)==0x30000 and vm.reg_read(UC_ARM_REG_R0)==0
    return events


def exercise(path):
    mod = module(path)
    summary = {}
    for forced in (False,True):
        for faults,store in [*((f,True) for f in product(SETTINGS,repeat=2)),(('ok','ok'),False)]:
            files = {} if forced else {EXE:'current',STAGE:'backup',MARKER:''}
            events = boot(mod, files, faults, store, forced=forced)
            expected = [['store',store]]
            if store:
                for i,fail in enumerate(faults):
                    expected.append(['open',i,fail!='open'])
                    if fail!='open':
                        expected.append(['query',i,int(fail!='query')])
                        if fail!='query':
                            expected.append(['set',i,(0x12,0x82)[i],int(fail!='set')])
            expected.append(['decision',int(forced)])
            expected += ([['copy_request'],['shell',RECOVERY,1]] if forced else
                         [['read',MARKER,True],['read',STAGE,True],['delete',0],['move',0],['loader','backup',0]])
            assert events==expected, events
            key = ('forced' if forced else 'staged')+'-'+('-'.join(faults) if store else 'store')
            summary[key] = events
    # Preserve the resulting in-memory directory across simulated startups.
    # These sets are separate persistence assumptions, never FAT replay.
    def restart(backup='backup', **kwargs):
        files = {MARKER:'',EXE:'current',STAGE:backup}
        stages = [boot(mod,files,**kwargs),boot(mod,files),boot(mod,files)]
        return files, [[e for e in seq if e[0] in ('loader','shell','delete','move')] for seq in stages]

    successful = [['loader','backup',0]]
    missing = [['loader',None,2],['shell',SHELL,1]]
    damaged = [['loader','partial',193],['shell',SHELL,1]]
    for case,opts,first,second,third,final in [
            ('cut',dict(cut_after_delete=True),[['delete',0]],
             [['delete',2],['move',0]]+successful,successful,'backup'),
            ('delete-error',dict(delete_fails=True),[['delete',5],['move',183],['loader','current',0]],
             [['delete',0],['move',0]]+successful,successful,'backup'),
            ('move-error',dict(move_fails=True),[['delete',0],['move',5]]+missing,
             [['delete',2],['move',0]]+successful,successful,'backup'),
            ('corrupt-backup',dict(backup='partial'),[['delete',0],['move',0]]+damaged,
             damaged,damaged,'partial')]:
        files,observed = restart(**opts)
        assert observed == [first,second,third] and files == {EXE:final,MARKER:''}
        summary[case] = observed
    # Repeat a denied move or a denied delete without changing the failure.
    for denied,opts,end in [('move',dict(move_fails=True),missing),
                            ('delete',dict(delete_fails=True),[['loader','current',0]])]:
        files = {MARKER:'',EXE:'current',STAGE:'backup'}
        for _ in range(3):
            seq = boot(mod,files,**opts)
            assert seq[-len(end):] == end and files[STAGE]=='backup' and MARKER in files
        summary['persistent-'+denied] = seq
    files = {EXE:'current', STAGE:'backup'}
    seq = boot(mod,files)
    assert seq[-2:] == [['read',MARKER,False],['loader','current',0]] and files[STAGE]=='backup'
    summary['no-marker'] = seq
    files = {MARKER:''}
    seq = boot(mod,files,shell_fails=True)
    assert seq[-3:] == [['read',STAGE,False],['loader',None,2],['shell',SHELL,0]]
    summary['no-loader-no-shell'] = seq
    return summary


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(exercise(parser.parse_args().rom),indent=2))
