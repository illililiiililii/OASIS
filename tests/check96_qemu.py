"""Fixed A8 payloads in an independent RealView CPU and a fresh Unicorn CPU.
No guest image, network, host USB, semihosting, microphone or phone access.
"""
from array import array
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess as sp
from tempfile import TemporaryDirectory
from time import perf_counter_ns,sleep,thread_time_ns

import psutil
from engine95_tlb import AREA

ROOT=AREA.parent/'qemu96'
BIN=ROOT/'qemu-system-arm.exe'
ARM=Path(os.environ['LOCALAPPDATA'])/'i30-phase5-tools/arm-gnu-14.2/bin'
EXE='6b7d3739f59ed2c2fd9861be75dc1680a124cb9b85765be345d669b75502e0e6'
LIST='6624c8d815305b5bc91a420b4e523a9e80965be18f0fc37b0c215f3c73a4c214'
UART=0x10009000
RAM=0x200000
ENTRY=0x10000
PIXELS=800*480


def validate():
    if not __debug__ or ROOT.resolve()!=ROOT or BIN.resolve()!=BIN:
        raise ValueError('private checks required')
    assert sha256(BIN.read_bytes()).hexdigest()==EXE
    raw=(ROOT/'local-packages.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==LIST
    hashes={k:h for k,p,d,h in map(json.loads,raw.splitlines())}
    assert len(hashes)==108 and set(hashes)=={p.name for p in ROOT.glob('*.dll')}
    for k,h in hashes.items():
        f=ROOT/k
        assert f.parent==ROOT and f.resolve()==f and sha256(f.read_bytes()).hexdigest()==h


def payload(d,kind):
    # Output is a complete word or a full 800x480 test surface.
    scale=16 if kind=='alu' else 64
    count={'alu':4194304,'rw':524288,'surface':PIXELS}[kind]
    repeat=scale if kind=='surface' else 1
    if kind!='surface':
        count*=scale
    load='ldr r0,[r1]' if kind=='rw' else ''
    write='str r0,[r1]' if kind=='rw' else 'str r0,[r1],#4' if kind=='surface' else ''
    finish='str r0,[r1]' if kind=='alu' else ''
    code=f""".syntax unified
.cpu cortex-a8
.arm
.text
ldr r4,={UART}
mov r5,#65
mov r0,#0
mov r3,#{repeat}
str r5,[r4]
1: ldr r1,={RAM}
ldr r2,={count}
2: {load}
add r0,r0,#17
{write}
subs r2,r2,#1
bne 2b
subs r3,r3,#1
bne 1b
{finish}
dsb sy
mov r5,#66
str r5,[r4]
3: wfi
b 3b
.ltorg
"""
    (d/'bench.s').write_text(code,encoding='ascii')
    for tool,args in [('as',['-o','bench.o','bench.s']),('objcopy',['-O','binary','bench.o','arm.bin'])]:
        sp.run([str(ARM/('arm-none-eabi-'+tool+'.exe')),*args],cwd=d,check=True,
               timeout=15,capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
    n=PIXELS if kind=='surface' else 1
    return (d/'arm.bin').read_bytes(),array('I',(17*x for x in range(count*repeat-n+1,count*repeat+1))).tobytes()


def record(stamps,result,expected,**extra):
    assert result==expected
    (t0,c0),(t1,c1)=stamps
    assert t1>t0 and c1>=c0
    return dict(wall_ms=round((t1-t0)/1e6,4),cpu_ms=round((c1-c0)/1e6,4),**extra)


def unicorn_run(raw,expected):
    from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
    from unicorn.arm_const import UC_CPU_ARM_CORTEX_A8
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    u.mem_map(ENTRY,4096)
    u.mem_map(RAM,0x200000)
    u.mem_write(ENTRY,raw)
    stamps=[]
    def marker(cpu,offset,size,value,data):
        stamp=perf_counter_ns(),thread_time_ns()
        assert offset==0 and size==4 and value==65+len(stamps)
        stamps.append(stamp)
        if value==66:
            cpu.emu_stop()
    u.mmio_map(UART,4096,None,None,marker,None)
    u.emu_start(ENTRY,ENTRY+len(raw),timeout=25_000_000)
    return record(stamps,u.mem_read(RAM,len(expected)),expected)


def qemu_run(d,expected):
    env=dict(SystemRoot=os.environ['SystemRoot'],PATH=str(ROOT)+';'+os.environ['SystemRoot']+'\\System32',
             TEMP=str(d),TMP=str(d),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
    opts=['-M','realview-pb-a8','-cpu','cortex-a8','-accel','tcg,thread=single','-m','128M',
          '-nodefaults','-no-user-config','-display','none','-nic','none','-audio','none',
          '-S','-monitor','stdio','-serial','file:report.bin',
          '-device','loader,file=arm.bin,addr=0x10000,cpu-num=0,force-raw=on']
    start=perf_counter_ns()
    p=sp.Popen([str(BIN),*opts],cwd=d,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env=env,
               creationflags=sp.CREATE_NO_WINDOW)
    log=d/'report.bin'
    stamps=[]
    try:
        child=psutil.Process(p.pid)
        while not log.exists() and p.poll() is None and perf_counter_ns()-start<5_000_000_000:
            sleep(.01)
        assert log.exists() and not log.read_bytes()
        # Wait for the real HMP prompt before sending input. On Windows an
        # early first console byte may otherwise be consumed during startup.
        import queue,threading
        ready=queue.Queue(maxsize=1)
        def banner():
            buf=b''
            while len(buf)<512 and b'(qemu)' not in buf:
                part=p.stdout.read(1)
                if not part:
                    break
                buf+=part
            ready.put(b'(qemu)' in buf)
        reader=threading.Thread(target=banner,daemon=True)
        reader.start()
        assert ready.get(timeout=5)
        reader.join(timeout=1)
        assert not reader.is_alive()
        p.stdin.write(b'\ncont\n')
        p.stdin.flush()
        previous=perf_counter_ns()
        gaps=[]
        while p.poll() is None and perf_counter_ns()-start<25_000_000_000:
            n=len(log.read_bytes())
            t=perf_counter_ns()
            if n!=len(stamps):
                assert n==len(stamps)+1,(n,stamps,log.read_bytes()[:6])
                ct=child.cpu_times()
                stamps.append((t,round((ct.user+ct.system)*1e9)))
                gaps.append(round((t-previous)/1e6,4))
                if n==2:
                    break
            previous=t
            sleep(.0005)
    finally:
        command=f'stop\npmemsave {RAM} {len(expected)} result.bin\nquit\n'
        try:
            # Keep the HMP pipe open through quit. Early EOF can lose the
            # last command on Windows. This child has no persistent state.
            if p.poll() is None:
                p.stdin.write(command.encode('ascii'))
                p.stdin.flush()
                p.wait(timeout=10)
        finally:
            if p.poll() is None:
                p.kill()
            output,err=p.communicate(timeout=5)
    assert not err and p.returncode==0 and log.read_bytes()==b'AB',err[:200]
    return record(stamps,(d/'result.bin').read_bytes(),expected,marker_poll_ms=gaps,
                  init_ms=round((stamps[0][0]-start)/1e6,4))


def run(small):
    validate()
    from oasis92_preference import LocalThread
    assert LocalThread().masks()==(0xf00,4095)
    result={}
    for kind in ('alu','rw','surface'):
        cases=[]
        uncertain=[]
        with TemporaryDirectory(dir=ROOT,prefix='arm96-') as w:
            raw,expected=payload(Path(w),kind)
            for name in (['qemu','unicorn'] if small else ['unicorn','qemu','qemu','unicorn']*2):
                for _ in range(4):
                    with TemporaryDirectory(dir=w,prefix='case-') as t:
                        d=Path(t)
                        (d/'arm.bin').write_bytes(raw)
                        row=qemu_run(d,expected) if name=='qemu' else unicorn_run(raw,expected)
                    if name=='qemu' and sum(row['marker_poll_ms'])>=.05*row['wall_ms']:
                        uncertain.append(dict(engine=name,slot=len(cases),**row))
                        continue
                    cases.append(dict(engine=name,**row))
                    break
                else:
                    raise RuntimeError(('uncertain marker timestamps',uncertain))
        result[kind]=dict(code=sha256(raw).hexdigest(),size=len(expected),hash=sha256(expected).hexdigest(),
                          runs=cases,uncertain=uncertain,median_ms={name:median(r['wall_ms'] for r in cases if r['engine']==name)
                                                for name in ('unicorn','qemu')})
    return result


if __name__=='__main__':
    import sys
    assert sys.argv[1:] in ([],['smoke'])
    print(json.dumps(run(bool(sys.argv[1:])),allow_nan=False))
