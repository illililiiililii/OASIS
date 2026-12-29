"""PC lab. Compare translation of unrelated ARM code, warm code and GLES entries."""
from statistics import median
from time import perf_counter_ns,thread_time_ns
import json

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC
from gd13my_software_gl import thunks
from test_thunks92 import ADD, FIRST, bind, run


def measure(rows,compact):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    start=0x100000
    count=131072
    end=start+4*count
    cpu.mem_map(start,end-start+4096)
    cpu.mem_write(start,ADD*count)
    cpu.mem_map(FIRST&~4095,4096)
    cpu.mem_write(FIRST,b''.join(row[2] for row in rows))
    seen=[]
    def receive(engine,pc,size,target):
        assert size==4 and bytes(engine.mem_read(pc,16))==target[1]
        seen.append((pc,target[0]))
        engine.reg_write(UC_ARM_REG_PC,pc+16)
    bind(cpu,receive,compact,rows)
    def time(lo,hi,n):
        wall=perf_counter_ns()
        thread=thread_time_ns()
        for _ in range(n):
            cpu.emu_start(lo,hi)
        cost=thread_time_ns()-thread
        elapsed=perf_counter_ns()-wall
        assert cpu.reg_read(UC_ARM_REG_PC)==hi
        return [round(t/(1e6*n),6) for t in (cost,elapsed)]
    cold=time(start,end,1)
    hot=time(start,end,128)
    assert cpu.reg_read(UC_ARM_REG_R0)==129*count and not seen
    imports=time(FIRST,rows[-1][0]+16,64)
    assert seen==[(pc,num) for pc,num,_ in rows]*64 and cpu.reg_read(UC_ARM_REG_R0)==129*count
    return dict(cold=cold,warm=hot,imports=imports)


def compare():
    from check89_live import lab
    from check89_live import v
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    rows=list(thunks(lab.NAV))
    assert len(rows)==53
    assert run(True,True)==run(False,True) and run(True,False)==run(False,False)
    data=[[],[]]
    for compact in (0,1,1,0,0,1,1,0):
        data[compact].append(measure(rows,compact))
    medians={k:[list(map(median,zip(*(row[k] for row in group)))) for group in data]
             for k in data[0][0]}
    return dict(arm_instructions=131072,imports=53,thread_and_wall_ms=data,medians=medians)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(compare(),indent=2,allow_nan=False))
