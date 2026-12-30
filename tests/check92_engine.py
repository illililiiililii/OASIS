"""ABBA timing of separately compiled ARM engines in fresh processes. No user windows."""
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
from struct import pack
import subprocess
import sys
from time import perf_counter_ns,thread_time_ns

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92/engine'
PINS={'pages1':'08ac4723c3ef98b53aad88d65584abad8f6faf1bb71e0d2210abb527ab636177',
      'store1':'ce51196a97492673b5d49c1209bbe5ac11773149a2b8f1607737965bafd43a34',
      'region1':'aafaf5ba031083a373749349f52276d365988d238329763519168d8f436b15b6',
      'tlb1':'445d5bee79341ab2bc3294327a11ee51668e39cc3c20e369e61f5121a1954682',
      'cost2':'d157f0056cd318966e42e530b1626913bfde331feb6e2f3f8f1a3d97da82466f',
      'reference1':'c00d37c5c0bb92d0914319f927a1d77b1333f86fae3555ab4ccd2e8081d7063a',
      'dispatch1':'58617690bd682d0875345a56b7530a68e1e6e5639e13be6c9ff040c867961866',
      'single1':'6ec3450ba2af534cd27f667665f9255eb0212032e5d0b384b7327d4f6b303e62'}


def check(folder):
    directory=ROOT/folder/'build'
    unit=directory/'unicorn.dll'
    if unit.resolve(strict=True)!=unit or sha256(unit.read_bytes()).hexdigest()!=PINS[folder]:
        raise ValueError('revalidate the local build and pin it before timing')
    return unit


def blocks():
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R3,UC_ARM_REG_PC
    from gd13my_block_clock import BlockClock,NO_DEADLINE
    from check89_live import lab,PINS as originals
    assert lab.file_hash(lab.CLOCK)==originals[lab.CLOCK]
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    calls=[]
    count=32768
    base=0x100000
    end=base+16*count
    u.mem_map(base,end-base+4096)
    u.mem_write(base,pack('<4I',0xe2800001,0xe0233000,0xe5810000,0xeaffffff)*count)
    u.reg_write(UC_ARM_REG_R1,end+32)
    clock=BlockClock(u,lambda cpu,pc,size,ctx:calls.append((clock.units,pc,size)),lab.CLOCK)
    clock.service_at=NO_DEADLINE
    clock.prefetch_pc=base+16*12345
    def time(n,already):
        wall,cpu=perf_counter_ns(),thread_time_ns()
        for _ in range(n):
            u.emu_start(base,end)
        delta=thread_time_ns()-cpu
        duration=perf_counter_ns()-wall
        iters=n+already
        assert calls==[(4*(i*count+12346),clock.prefetch_pc,16) for i in range(iters)]
        assert clock.units==4*iters*count and u.reg_read(UC_ARM_REG_PC)==end
        assert u.reg_read(UC_ARM_REG_R0)==u.reg_read(UC_ARM_REG_R3)==iters*count
        assert bytes(u.mem_read(end+32,4))==pack('<I',iters*count)
        return [round(t/(n*1e6),5) for t in (delta,duration)]
    return dict(cold=time(1,0),warm=time(64,1))


def sample(name):
    unit=check(name)
    from unicorn.unicorn_py3.unicorn import uclib
    from unicorn import uc_arch_supported,UC_ARCH_ARM,UC_ARCH_X86
    assert Path(uclib._name).samefile(unit)
    assert uc_arch_supported(UC_ARCH_ARM) and not uc_arch_supported(UC_ARCH_X86)
    from check92_preference import evaluate
    from oasis92_preference import LocalThread
    driver=LocalThread()
    assert driver.masks()==(0xf00,4095)
    measurements=blocks()
    state,timing=evaluate('packed',driver,2_000_000)
    assert state[11]==123
    measurements['clock_irq']=[timing['cpu_ms'],timing['ms']]
    return dict(engine=name,measurements=measurements,trace=sha256(repr(state).encode('ascii')).hexdigest())


def compare(names, *, module='check92_engine'):
    if module not in ('check92_engine','check92_dispatch'):
        raise ValueError('unknown engine comparison')
    rows=[]
    for index in (0,1,1,0,0,1,1,0):
        name=names[index]
        unit=check(name)
        env={**os.environ,'LIBUNICORN_PATH':str(unit.parent)}
        run=subprocess.run([sys.executable,'-B','-W','ignore','-m',module,name],
                           env=env,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
        if run.returncode:
            raise RuntimeError(run.stderr.decode('utf8','replace')[-800:])
        record=json.loads(run.stdout)
        assert record['engine']==name
        rows.append(record)
    assert len({r['trace'] for r in rows})==1
    if module=='check92_dispatch':
        assert all(r['edges']==rows[0]['edges'] for r in rows)
        for r in rows:
            r['edge_sha256']=sha256(repr(r.pop('edges')).encode('ascii')).hexdigest()
    medians={name:{key:list(map(median,zip(*(r['measurements'][key] for r in rows if r['engine']==name),
                                         strict=True))) for key in rows[0]['measurements']} for name in names}
    return dict(blocks=32768,warm_repetitions=64,irq_instructions=16000000,device_polls=123,
                dll_sha256={k:PINS[k] for k in names},columns=['thread_ms','wall_ms'],medians=medians,rows=rows)


if __name__=='__main__':
    if not __debug__ or Path.cwd()!=ROOT.parents[2]/'Repo':
        raise ValueError('checked isolated lab only')
    args=sys.argv[1:]
    result=sample(*args) if args else compare(('reference1','single1'))
    print(json.dumps(result,indent=2,allow_nan=False))
