"""Validate the ARM raw scanner against RAM-only OEM traces, never a live disk."""
from oasis_pages26_arm import compile_probe
from oasis27_cut import PREPARED
from pathlib import Path
from oasis27_results import PINS, CASES, RUN, apply, mmap, STOCK, file_hash
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from struct import pack, unpack
import json


def run():
    if not __debug__ or file_hash(STOCK)!='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197':
        raise ValueError('Unknown profile')
    u,pc=compile_probe('#include "oasis_fat27.h"\nint probe(Scan27 *s){return scan27(s);}')
    stub,ctx=0x30000,0x40000
    u.mem_map(stub,0x30000)
    u.mem_write(ctx,pack('<I',stub))
    results={}
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        reads=0
        error=None
        def fetch(cpu,addr,size,unused):
            nonlocal reads
            reads+=1
            lba=cpu.reg_read(UC_ARM_REG_R0)
            start=cpu.reg_read(UC_ARM_REG_R1)
            assert lba<524288 and ctx+24<=start<=ctx+73241-512
            raw=data[lba*512:(lba+1)*512]
            if error=='split' and lba==7680: raw=bytes([raw[0]^1])+raw[1:]
            if error=='bpb' and lba==0: raw=raw[:13]+bytes([2])+raw[14:]
            if error=='loop' and lba in (3072,7680): raw=raw[:8]+pack('<I',2)+raw[12:]
            if error=='backup' and lba==6: raw=raw[:44]+pack('<I',3)+raw[48:]
            if error in ('dirty','hard_error','reserved') and lba in (3072,7680):
                bit={'dirty':59,'hard_error':58,'reserved':0}[error]
                raw=pack('<Q',unpack('<Q',raw[:8])[0]^(1<<bit))+raw[8:]
            if error=='bad_info' and lba==7: raw=bytes(4)+raw[4:]
            if error=='free_hint' and lba==1: raw=raw[:488]+pack('<I',512001)+raw[492:]
            if error=='next_hint' and lba==7: raw=raw[:492]+pack('<I',1)+raw[496:]
            cpu.mem_write(start,raw)
            cpu.reg_write(UC_ARM_REG_R0,511 if lba==error else 512)
            cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
        u.hook_add(UC_HOOK_CODE,fetch,begin=stub,end=stub)
        def check(tag,status,fault=None):
            nonlocal reads,error
            reads,error=0,fault
            u.reg_write(UC_ARM_REG_R0,ctx)
            u.reg_write(UC_ARM_REG_SP,0x2fff0)
            u.reg_write(UC_ARM_REG_LR,0x2fff8)
            u.emu_start(pc,0x2fff8,count=120000000)
            got=u.reg_read(UC_ARM_REG_R0)
            assert u.reg_read(UC_ARM_REG_PC)==0x2fff8 and got==status,(tag,got,hex(u.reg_read(UC_ARM_REG_PC)))
            owned,allocated,outside,largest=unpack('<4I',u.mem_read(ctx+4,16))
            results[tag]=dict(status=got,reads=reads,owned=owned,allocated=allocated,
                              outside=outside,largest=largest)
        def overlay(name,pin):
            path=RUN/name/'writes.bin'
            assert file_hash(path)==pin
            apply(data,path)
        check('stock',0)
        assert results['stock']['largest']==70796
        for tag,fault,status in [('short_bpb',0,1),('geometry','bpb',2),('short_mirror',7680,1),
                                 ('different_mirror','split',3),('root_cycle','loop',4),
                                 ('short_directory',12288,1),('short_backup',6,1),
                                 ('short_backup_info',7,1),('short_info',1,1),
                                 ('backup','backup',10),('dirty','dirty',9),
                                 ('hard_error','hard_error',9),('reserved','reserved',9),
                                 ('bad_info','bad_info',11),('free_hint','free_hint',11),
                                 ('next_hint','next_hint',11)]:
            check(tag,status,fault)
        for name,pin in PINS[:2]: overlay(name,pin)
        check('full',9)
        overlay(*PINS[2])
        check('no_usb',9)
        k,pin,cold=CASES[1]
        overlay(k,pin)
        overlay(k+'-cold',cold)
        check('returned',9)
        assert results['returned']['owned']==0  # Rejected before walking.
        # Reset to immutable baseline via a fresh read-only copy below.
        with mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,offset=2048*512) as trial:
            data=trial
            for name,pin in PINS: overlay(name,pin)
            cut=RUN/k/'cut-8.bin'
            assert file_hash(cut)=='425c55bebdf55f786705775dc08500c01d33a850470c035887421ffa7d1f12e9'
            apply(data,cut)
            check('cut',9)
            overlay('side27-restore-interrupted','042a7c808988a1074fbaed0c4e77fcb98720baf2accd7b3c5e5174d2724798d3')
            check('second_return',9)
            for name in ('cut','second_return'):
                assert results[name]['owned']==0  # See separate orphan diagnostics.
        for n,status in [(3554,3),(3555,7)]:
            saved=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis27'
            evidence=json.loads((saved/f'post{n}.json').read_bytes())
            with mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,offset=2048*512) as data:
                assert file_hash(PREPARED[0])==PREPARED[1]
                apply(data,PREPARED[0])
                cut=RUN/'ordered27'/f'cut-{n}.bin'
                assert file_hash(cut)==evidence['cut_hash']
                apply(data,cut)
                check(f'cut_{n}',status)
                overlay(f'retry27-{n}',evidence['trace']['journal'])
                tag=f'retry_{n}'
                check(tag,7)
                assert results[tag]['allocated']-results[tag]['owned']==68505
    print(json.dumps(results,indent=2))


if __name__=='__main__':
    run()
