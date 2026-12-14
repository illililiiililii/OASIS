"""Count mocked FAT lookups while stock CE code fills its extent window."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import sys
from unicorn import UC_HOOK_CODE


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo',type=Path,required=True)
    p.add_argument('--firmware',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    original=subprocess.check_output(['git','-C',str(a.astra_repo),'show','43a0f44:tools/av9_cost.py'])
    if (a.astra_repo/'tools/av9_cost.py').read_bytes().replace(b'\r\n',b'\n') != original.replace(b'\r\n',b'\n'):
        raise ValueError('Astra helper differs from pinned commit')
    sys.path.insert(0,str(a.astra_repo/'tools'))
    from av9_cost import setup,window
    cpu=setup(a.firmware)
    out=[]
    for count in (1,8,9,10,17):
        starts=list(range(20,20+count*3,3))
        for i,c in enumerate(starts):
            cpu.mem_write(0x1000000+4*c,struct.pack('<II',c+1,c+3 if i+1<count else 0xfffffff))
        calls=[0]
        def lookup(*_): calls[0]+=1
        hook=cpu.hook_add(UC_HOOK_CODE,lookup,begin=0xc02cf540,end=0xc02cf540)
        try: low,high,index=window(cpu,starts,[2]*count)
        finally: cpu.hook_del(hook)
        out.append(dict(runs=count,clusters=2*count,lookup_calls=calls[0],
                        window_start_bytes=low,window_end_bytes=high,last_index=index))
    with a.output.open('x',encoding='utf-8') as f:
        json.dump({'scope':'Unicorn stock ARM loop, RAM FAT and no-op locks', 'cases':out},f,indent=2);f.write('\n')


if __name__=='__main__': main()
