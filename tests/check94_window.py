"""Compare CE, Tk and the separate signal panel without sending Windows messages."""
import ctypes as c
from ctypes.wintypes import BOOL,DWORD,HANDLE,HWND
from functools import lru_cache
import json
from pathlib import Path
import sys
from time import monotonic,sleep,time


@lru_cache(maxsize=1)
def _gui_api():
    kernel=c.WinDLL('kernel32',use_last_error=True)
    user=c.WinDLL('user32',use_last_error=True)
    kernel.OpenProcess.argtypes=(DWORD,BOOL,DWORD)
    kernel.OpenProcess.restype=HANDLE
    kernel.CloseHandle.argtypes=(HANDLE,)
    kernel.CloseHandle.restype=BOOL
    user.GetGuiResources.argtypes=(HANDLE,DWORD)
    user.GetGuiResources.restype=DWORD
    return kernel,user


def gui_counts(pid):
    """Read current GUI object counts, closing the query handle on all paths."""
    kernel,user=_gui_api()
    handle=kernel.OpenProcess(0x1000,False,pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        result={}
        for key,code in (('gdi',0),('user',1)):
            c.set_last_error(0)
            n=user.GetGuiResources(handle,code)
            if not n and c.get_last_error():
                raise c.WinError(c.get_last_error())
            result[key]=n
        return result
    finally:
        if not kernel.CloseHandle(handle):
            raise c.WinError(c.get_last_error())


def monitor(name,pid,handle,panel,other,duration,*,resources=False):
    from oasis91_meter import ROOT,snapshot
    import psutil
    if not __debug__ or not 5<=duration<=900:
        raise ValueError('bounded local observation required')
    log=ROOT/name
    first=snapshot(log)
    parent,child=map(psutil.Process,(pid,panel))
    folder=Path(__file__).resolve().parents[1]/'tools'
    for owner,script in ((parent,'oasis90_drive.py'),(child,'oasis92_levels.py')):
        args=owner.cmdline()
        if owner.name().lower()!='pythonw.exe' or (Path(owner.cwd())/args[-2]).resolve()!=folder/script:
            raise ValueError('desktop required')
    assert child.cmdline()[-1]==str(pid) and parent in child.parents()
    assert parent.cmdline()[-1]=='bt-status' and abs(parent.create_time()-log.stat().st_birthtime)<8
    user=c.windll.user32
    def thread(process,h):
        value=DWORD()
        tid=user.GetWindowThreadProcessId(HWND(h),c.byref(value))
        if not process.is_running() or not tid or value.value!=process.pid:
            raise ProcessLookupError('desktop ended')
        return tid
    def sample(process,h,tid):
        if thread(process,h)!=tid:
            raise ProcessLookupError('window changed')
        times={r.id:r.user_time+r.system_time for r in process.threads()}
        clock=process.cpu_times()
        memory=process.memory_info()
        extra=dict(private=memory.private,**gui_counts(process.pid)) if resources else {}
        if resources and thread(process,h)!=tid:
            raise ProcessLookupError('window changed during query')
        return dict(ui=round(times[tid],6),cpu=round(sum(times.values()),6),
                    process_cpu=round(clock.user+clock.system,6),
                    top=round(max(times.values()),6),threads=len(times),handles=process.num_handles(),
                    mib=round(memory.rss/2**20,2),minimized=bool(user.IsIconic(HWND(h))),**extra)
    gui,signal=thread(parent,handle),thread(child,other)
    psutil.cpu_percent(percpu=True)
    begin=monotonic()
    while monotonic()-begin<duration:
        sleep(1.)
        row=snapshot(log)
        if any(first[k]!=row[k] for k in ('boundary','auth','released','closed')):
            raise ValueError('session changed')
        displays=[s.split() for s in log.read_bytes().splitlines() if s.startswith(b'display90 ') and len(s.split())==4]
        window=sample(parent,handle,gui)
        levels=sample(child,other,signal)
        current=dict(wall=round(time(),3),guest=row['t'],lcd=row['lcd'],video=row['pc_video'],
                     window=window,levels=levels,display=list(map(float,displays[-1][1:])),
                     load=psutil.cpu_percent(percpu=True))
        print(json.dumps(current,allow_nan=False),flush=True)


if __name__=='__main__':
    options=sys.argv[2:]
    resources=options[-1:]==['resources']
    monitor(sys.argv[1],*map(int,options[:-1] if resources else options),resources=resources)
