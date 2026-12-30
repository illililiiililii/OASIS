"""Read-only PC audio path. No playback, recording, USB access or mixer writes."""
from pathlib import Path
from functools import lru_cache
from typing import NamedTuple
from time import monotonic

from oasis92_sink import FLOOR


def signals(samples):
    counts=[0]*6
    for bt,ce,device in samples:
        if not all(0<=p<=1 for p in (bt,ce,device)):
            raise ValueError('invalid peak')
        b,c,d=bt>FLOOR,ce>FLOOR,device>FLOOR
        for i,hit in enumerate((b,c,d,b and d,c and d,b and c and d)):
            counts[i]+=hit
    if not samples:
        raise ValueError('no samples')
    return dict(zip(('bt','ce','device','bt_out','ce_out','both_out'),counts,strict=True))


def timeline(samples):
    """One bit per lane and instant, no identifiers or audio retained."""
    if len(samples)!=20:
        raise ValueError('complete meter window required')
    return tuple((int(b>FLOOR) | (int(c>FLOOR)<<1) | (int(d>FLOOR)<<2))
                 for b,c,d in samples)


def route_label(trace):
    """Signal order in one complete meter window. Do not infer focus or audibility."""
    if len(trace)!=20 or any(type(v) is not int or not 0<=v<8 for v in trace):
        raise ValueError('complete three-lane observation required')
    dim='#cbdbed'
    amber='#ffdb96'
    paired='#77edc2'
    missing=[v for v in trace if 0<v<4]
    if missing:
        lanes=('BT' if not any(v&2 for v in missing) else
               'CE' if not any(v&1 for v in missing) else 'BT·CE')
        if not any(v&4 for v in trace):
            return lanes+' 수신 · 출력 미감지',amber
        return f'{lanes} 수신만 {len(missing)}회',amber
    linked=[v for v in trace if v>4]
    if not linked:
        return ('기본 출력만 감지','#79c6ff') if 4 in trace else ('신호 없음',dim)
    if len(linked)<2:
        return '순간 신호',dim
    if linked.count(7)>=2:
        return 'BT + CE 동시 감지',paired
    if len(set(linked))==1:
        return ('BT와 기본 출력' if linked[0]==5 else 'CE와 기본 출력'),paired
    # Only label an ordered change if both sides were independently
    # observed at least twice with the endpoint and never overlapped.
    if 7 not in linked and min(linked.count(5),linked.count(6))>=2:
        changes=sum(a!=b for a,b in zip(linked,linked[1:]))
        if changes==1:
            return ('BT → CE' if linked[0]==5 else 'CE → BT'),paired
        return 'BT·CE 교차 감지',paired
    return '복합 신호',dim


def path_detail(counts,lane):
    if counts is None:
        return '—'
    if lane==2:
        paired=counts['bt_out']+counts['ce_out']-counts['both_out']
        rest=counts['device']-paired
        return f'입력과 동시 {paired}회   출력만 {rest}회'
    key=('bt','ce')[lane]
    n=counts[key]
    matched=counts[key+'_out']
    return f'출력과 동시 {matched}회   수신만 {n-matched}회'


class PathNotice(NamedTuple):
    lane: int
    reason: str


class Unavailable(ValueError):
    def __init__(self,notice):
        super().__init__('audio path unavailable')
        self.notice=notice


def pick(sessions,owner,service):
    speakers=[s for s in sessions if s.ProcessId==owner]
    sinks=[s for s in sessions if s.ProcessId==service and s.DisplayName.endswith(' A2DP SNK)')]
    if not owner or not service or owner==service:
        raise ValueError('unique CE and sink sessions required')
    for lane,group in enumerate((sinks,speakers)):
        if len(group)!=1:
            raise Unavailable(PathNotice(lane,'multiple' if group else 'missing'))
    for lane,s in enumerate((sinks[0],speakers[0])):
        if not s.InstanceIdentifier or s.State not in (0,1):
            raise Unavailable(PathNotice(lane,'expired'))
    return sinks[0],speakers[0]


class VolumeNotice(NamedTuple):
    """Only a lane and a reason cross the COM worker boundary."""
    lane: int
    reason: str


class Protected(ValueError):
    def __init__(self,notice=None):
        super().__init__('protected output')
        self.notice=notice if isinstance(notice,VolumeNotice) else None


def identity(endpoint,pair):
    def check(lane,volume,level):
        if volume.GetMute():
            raise Protected(VolumeNotice(lane,'mute'))
        if not 0<level<=1:
            raise Protected(VolumeNotice(lane,'zero' if level==0 else 'invalid'))
    if not endpoint.id:
        raise Protected()
    # The session pair is selected in BT, CE order. Report the first
    # blocking control only. Never probe more controls after a rejection.
    if len(pair)!=2:
        raise ValueError('both output sessions required')
    master=endpoint.EndpointVolume
    check(2,master,master.GetMasterVolumeLevelScalar())
    for lane,session in enumerate(pair):
        level=session.SimpleAudioVolume
        check(lane,level,level.GetMasterVolume())
    return endpoint.id,*(s.InstanceIdentifier for s in pair)

ROOT=Path(__file__).resolve().parent
MODES=('bt-pcm','bt-fast','bt-ready','bt-uyvy','bt-rows','bt-guide','bt-status')


def locate(pid=None):
    import psutil
    candidates=[]
    for proc in ([psutil.Process(pid)] if pid else psutil.process_iter(['name'])):
        try:
            if proc.name().lower()!='pythonw.exe':
                continue
            args=proc.cmdline()
            if (len(args)<3 or args[-1] not in MODES
                    or (Path(proc.cwd())/args[-2]).resolve()!=ROOT/'oasis90_drive.py'):
                continue
            wanted=[str(ROOT/'oasis63_receiver.ps1'),'-Open','-DesktopOwner',str(proc.pid),'-DesktopInput']
            for child in proc.children():
                if child.name().lower()!='powershell.exe':
                    continue
                cmd=child.cmdline()
                if '-File' in cmd and cmd[cmd.index('-File')+1:] in (wanted,wanted+['-GuardedRepair']):
                    candidates.append((proc,child))
        except (OSError,psutil.Error):
            continue
    if len(candidates)!=1:
        raise ValueError('one existing OASIS receiver required')
    return candidates[0]


def current(owner,receiver):
    import psutil
    from oasis92_sink import default_output,output_sessions
    if not owner.is_running() or not receiver.is_running():
        raise ProcessLookupError('receiver gone')
    service=psutil.win_service_get('Audiosrv').pid()
    # Use one endpoint for both lookups. Do not load icon, friendly name
    # or the rest of the property store at every boundary.
    device=default_output()
    candidates=output_sessions(device,owner.pid,service)
    # Enumeration can cross a device change, even on the final sample.
    # Discard the old result (including mute notices) before publishing it.
    def verify():
        if not owner.is_running() or not receiver.is_running():
            raise ProcessLookupError('receiver gone')
        if default_output().id!=device.id or psutil.win_service_get('Audiosrv').pid()!=service:
            raise Unavailable(PathNotice(2,'changed'))
    try:
        pair=pick(candidates,owner.pid,service)
        key=identity(device,pair)
    except (Unavailable,Protected):
        verify()
        raise
    verify()
    return (service,key),device,pair


def open_meters(owner,receiver):
    from pycaw.api.endpointvolume import IAudioMeterInformation as Meter
    import comtypes
    key,device,pair=current(owner,receiver)
    master=device._dev.Activate(Meter._iid_,comtypes.CLSCTX_ALL,None).QueryInterface(Meter)
    bt,ce=(s._ctl.QueryInterface(Meter) for s in pair)
    return key,(bt,ce,master)


class Recent:
    """Only validated, contiguous windows for a single endpoint and session pair."""
    limit=30

    def __init__(self):
        self.clear()

    def clear(self):
        self.previous=self.end=None
        self.rows=()

    def add(self,key,start,end,trace):
        if not key or len(trace)!=20 or any(v not in range(8) for v in trace) or not .75<=end-start<=3:
            self.clear()
            raise ValueError('incomplete observation')
        if key!=self.previous or self.end is None or not 0<=start-self.end<=.75:
            self.clear()
        self.previous,self.end=key,end
        # A row represents exactly 20 concurrent reads, not a rounded second.
        self.rows=(*self.rows[-(self.limit-1):],(end,trace))


def lane_summary(trace,lane):
    mask=1<<lane
    total=sum(bool(x&mask) for x in trace)
    unmatched=sum(bool(x&mask) and not x&(3 if lane==2 else 4) for x in trace)
    return total,unmatched


def summary_text(rows,selection=None):
    if not rows:
        return '최근 30구간   ·   막대를 선택하면 해당 구간의 신호를 확인할 수 있습니다.'
    if selection is not None:
        for i,(end,trace) in enumerate(reversed(rows)):
            if end==selection:
                parts=['방금' if not i else f'{i}구간 전']
                for lane,label in enumerate(('BT','CE','출력')):
                    n,miss=lane_summary(trace,lane)
                    parts.append(f'{label} {n}/20  단독 {miss}회')
                return '     '.join(parts)+'     ·     다시 누르면 전체'
    totals=[sum(lane_summary(t,k)[1] for _,t in rows) for k in range(3)]
    return (f'최근 {len(rows)}구간    ·    BT 수신만 {totals[0]}회     CE 수신만 {totals[1]}회'
            f'     출력만 {totals[2]}회    ·    막대를 눌러 상세 보기')


def same_path(start,end):
    if start==end:
        return
    # Only keys returned by current() can identify a specific changed lane.
    if all(isinstance(k,tuple) and len(k)==2 and isinstance(k[1],tuple) and len(k[1])==3
           for k in (start,end)):
        if start[0]!=end[0] or start[1][0]!=end[1][0]:
            raise Unavailable(PathNotice(2,'changed'))
        for lane in range(2):
            if start[1][lane+1]!=end[1][lane+1]:
                raise Unavailable(PathNotice(lane,'replaced'))
    raise ValueError('device changed')


class Window:
    """Each observation is independent. Never combine two endpoint lifetimes."""
    def __init__(self,owner,receiver):
        self.pair=(owner,receiver)
        self.recent=Recent()
        self.reset()

    def reset(self):
        self.key=self.meters=None
        self.samples=[]
        self.trace=()

    def poll(self):
        try:
            if not self.meters:
                self.key,self.meters=open_meters(*self.pair)
                self.since=monotonic()
            self.samples.append(tuple(m.GetPeakValue() for m in self.meters))
            if len(self.samples)<20:
                return None
            result=signals(self.samples)
            same_path(self.key,current(*self.pair)[0])
            row=timeline(self.samples)
            self.recent.add(self.key,self.since,monotonic(),row)
        except Exception:
            self.recent.clear()
            self.reset()
            raise
        self.reset()
        self.trace=row
        return result


class Monitor:
    """COM stays on a dedicated worker. Transfer only validated numeric snapshots."""
    def __init__(self,pid):
        import comtypes  # Initial package import belongs to the main thread.
        from threading import Event,Lock,Thread
        self.stop=Event()
        self.guard=Lock()
        self.pending=None
        self.trace=()
        self.rows=()
        self.thread=Thread(target=self.run,args=(pid,comtypes),name='OASIS output',daemon=False)
        self.thread.start()

    def publish(self,value):
        with self.guard:
            if not self.stop.is_set():
                self.pending=(monotonic(),value)

    def collect(self,pid):
        observer=None
        while not self.stop.is_set():
            delay=.05
            try:
                if observer is None:
                    observer=Window(*locate(pid))
                if self.stop.is_set():
                    return
                counts=observer.poll()
                if counts is not None:
                    self.publish((counts,observer.trace,observer.recent.rows))
            except ProcessLookupError:
                self.publish(ProcessLookupError)
                return
            except Unavailable as error:
                self.publish(error.notice)
                delay=3.
            except Protected as error:
                self.publish(error.notice or Protected)
                delay=2.
            except Exception:
                self.publish(ValueError)
                delay=3.
            self.stop.wait(delay)

    def run(self,pid,com):
        try:
            com.CoInitializeEx(0)
            try:
                self.collect(pid)
            finally:
                com.CoUninitialize()
        except Exception:
            self.publish(ProcessLookupError)

    def poll(self):
        with self.guard:
            item,self.pending=self.pending,None
        if item is None:
            return None
        stamp,sample=item
        if isinstance(sample,type) or monotonic()-stamp>3:
            self.trace=self.rows=()
            if isinstance(sample,type):
                raise sample()
            raise ValueError('expired observation')
        if isinstance(sample,PathNotice):
            self.trace=self.rows=()
            raise Unavailable(sample)
        if isinstance(sample,VolumeNotice):
            self.trace=self.rows=()
            raise Protected(sample)
        counts,self.trace,self.rows=sample
        return counts

    def close(self):
        self.stop.set()
        with self.guard:
            self.pending=None
        self.trace=self.rows=()


def quiet_after_ce(rows):
    """Use complete windows from Recent. A pause is not proof of focus loss."""
    if len(rows)<4:
        return False
    i=len(rows)-1
    while i>=0 and not any(rows[i][1]):
        i-=1
    if i<1 or len(rows)-1-i<2:
        return False
    # CE and default output together, with no BT activity. Look back
    # through contiguous CE windows, then at most two quiet windows.
    paired=0
    while i>=0:
        bits=rows[i][1]
        if any(v&1 for v in bits) or not any(v&2 for v in bits):
            break
        paired+=bits.count(6)
        i-=1
    if paired<2:
        return False
    for _ in range(3):
        if i<0:
            return False
        bits=rows[i][1]
        if any(bits):
            if bits.count(5)>=2 and not any(v&2 for v in bits):
                return True
            # A 20-read boundary can split the last paired sample and
            # a single BT-only tail. Never count either as a confirmed
            # previous interval. Require the adjacent, still paired row.
            if i<1 or tuple(bits) not in ((1,)+(0,)*19,(5,1)+(0,)*18,(5,)+(0,)*19):
                return False
            prior=rows[i-1][1]
            return prior[-1]==5 and prior.count(5)>=2 and all(x in (0,1,5) for x in prior)
        i-=1
    return False


def hint(counts,rows=()):
    gaps=[label for key,label in (('bt','BT'),('ce','가상 CE'))
          if counts[key]-counts[key+'_out']>=2]
    if gaps:
        return ' · '.join(gaps)+' 신호가 있을 때 기본 출력이 비는 구간이 있습니다. Windows 믹서를 확인하세요.'
    if counts['both_out']>=2:
        return 'BT와 가상 CE 신호가 기본 출력과 함께 감지됐습니다.'
    if counts['bt_out']>=2 and counts['ce_out']>=2:
        return 'BT와 가상 CE가 각각 기본 출력과 함께 감지됐습니다. 아래에서 신호 순서를 확인하세요.'
    if counts['bt_out']>=2:
        return 'BT와 기본 출력에 신호가 있습니다. 들리지 않으면 출력 기기를 확인하세요.'
    if counts['bt']>=2:
        return 'BT 수신 중입니다. Windows 기본 출력과 믹서를 확인하세요.'
    if counts['ce_out']>=2:
        return '가상 CE와 기본 출력에 신호가 있습니다. 음악은 휴대폰의 BT 출력을 확인하세요.'
    if counts['device']>=2:
        return '기본 출력에 신호가 있습니다. BT 음악과 가상 CE 출력은 확인되지 않았습니다.'
    if not (counts['bt'] or counts['ce'] or counts['device']) and quiet_after_ce(rows):
        return 'BT와 가상 CE 신호가 차례로 감지됐습니다. 음악이 멈췄다면 AA에서 재생 상태를 확인하세요.'
    return '재생 중에도 조용하면 휴대폰의 출력 기기와 재생 상태를 확인하세요.'

PLANS={'external':'설정   BT 음악 / USB 안내','bt':'BT 수신기'}


@lru_cache(maxsize=1)
def _pipe_api():
    import ctypes as c
    from ctypes.wintypes import BOOL,DWORD,HANDLE
    kernel=c.WinDLL('kernel32')
    standard=kernel.GetStdHandle
    standard.argtypes=[DWORD]
    standard.restype=HANDLE
    peek=kernel.PeekNamedPipe
    peek.argtypes=[HANDLE,c.c_void_p,DWORD,c.c_void_p,c.POINTER(DWORD),c.c_void_p]
    peek.restype=BOOL
    return standard,peek


def receiver_open():
    """The desktop never writes data. EOF invalidates this specific opening."""
    import ctypes as c
    from ctypes.wintypes import DWORD,HANDLE
    standard,peek=_pipe_api()
    read=standard(-10)
    if not read or read==HANDLE(-1).value:
        return False
    count=DWORD()
    return bool(peek(read,None,0,None,c.byref(count),None)) and not count.value


def start_for_desktop(owner,*,plan=None):
    import os
    from subprocess import Popen, CREATE_NO_WINDOW, PIPE
    import sys
    env=os.environ.copy()
    env.pop('OASIS_LEVELS_OWNER95',None)
    env.pop('OASIS_LEVELS_PLAN95',None)
    if plan is not None:
        if owner!=os.getpid() or plan not in PLANS:
            raise ValueError('local desktop required')
        env['OASIS_LEVELS_OWNER95']=str(owner)
        env['OASIS_LEVELS_PLAN95']=plan
    env['PYTHONPATH']=str(ROOT.parent.parent/'Workspace/astra72/monitor')
    return Popen([str(Path(sys.executable).with_name('pythonw.exe')),'-B','-s',str(Path(__file__).resolve()),
                  str(owner)],env=env,stdin=PIPE if plan else None,creationflags=CREATE_NO_WINDOW,cwd=ROOT.parent)


def beside(work,owner,size,gap=10):
    """Prefer either side, then below or above. Never move the CE window."""
    x0,y0,x1,y1=work
    l,t,r,b=owner
    w,h=size
    if min(w,h)<=0 or w>x1-x0 or h>y1-y0 or r<=l or b<=t:
        return None
    x,y=max(x0,min(l,x1-w)),max(y0,min(t,y1-h))
    for a,d in ((r+gap,y),(l-gap-w,y),(x,b+gap),(x,t-gap-h)):
        if x0<=a and a+w<=x1 and y0<=d and d+h<=y1:
            return a,d
    return None


def place_panel(root,owner):
    if not owner:
        return
    import ctypes as c
    from ctypes.wintypes import BOOL,DWORD,HWND,RECT,LPARAM
    import os
    if os.name!='nt' or not root.winfo_ismapped():
        return
    user=c.WinDLL('user32')
    class Info(c.Structure):
        _fields_=[('size',DWORD),('bounds',RECT),('work',RECT),('flags',DWORD)]
    def area(rect):
        return rect.left,rect.top,rect.right,rect.bottom
    def process(hwnd):
        pid=DWORD()
        user.GetWindowThreadProcessId(HWND(hwnd),c.byref(pid))
        return pid.value
    choices=[]
    @c.WINFUNCTYPE(BOOL,HWND,LPARAM)
    def find(hwnd,_):
        if process(hwnd)==owner and user.IsWindowVisible(HWND(hwnd)) and not user.IsIconic(HWND(hwnd)):
            name=c.create_unicode_buffer(256)
            user.GetWindowTextW(HWND(hwnd),name,len(name))
            if name.value.startswith('OASIS 90') and '직접 조작' in name.value:
                choices.append(hwnd)
        return True
    if not user.EnumWindows(find,0) or len(choices)!=1:
        return
    user.GetAncestor.restype=user.MonitorFromWindow.restype=HWND
    window=user.GetAncestor(HWND(root.winfo_id()),2)
    if not window or process(window)!=os.getpid():
        return
    target=HWND(choices[0])
    monitor=user.MonitorFromWindow(target,2)
    detail=Info(c.sizeof(Info))
    player,panel=RECT(),RECT()
    if (not monitor or not user.GetMonitorInfoW(HWND(monitor),c.byref(detail))
            or not user.GetWindowRect(target,c.byref(player))
            or not user.GetWindowRect(HWND(window),c.byref(panel))):
        return
    xy=beside(area(detail.work),area(player),(panel.right-panel.left,panel.bottom-panel.top))
    if xy:
        user.SetWindowPos(HWND(window),None,*xy,0,0,0x15)  # no size, z-order or focus change


class Panel:
    def __init__(self,root,owner,watch=None,plan=None):
        import tkinter as tk
        from tkinter import font
        self.root=root
        self.pid=owner
        self.task=self.observer=None
        self.active=True
        self.changed=0
        self.watch=watch
        self.expired=False
        self.guard_task=None
        setting=PLANS[plan] if watch else '연결 설정 미확인'
        root.title('OASIS 90   ·   음향 경로   |   Windows   ·   '+setting)
        root.configure(bg='#101f31')
        root.resizable(True,False)
        root.minsize(675,346)
        root.geometry('800x346')
        self.typefaces=[font.Font(root=root,family='Malgun Gothic',size=-size,weight=weight)
                        for size,weight in ((14,'normal'),(19,'bold'),(15,'bold'))]
        header=tk.Frame(root,bg='#101f31')
        header.pack(fill='x',padx=16,pady=(10,7))
        tk.Label(header,text='음향 경로',fg='#ffffff',bg='#101f31',font=self.typefaces[1]).pack(side='left')
        self.subtitle=tk.Label(header,fg='#adc5df',bg='#101f31',font=self.typefaces[0])
        self.subtitle.pack(side='left',padx=12)
        self.path=tk.Label(header,bg='#1b354e',font=self.typefaces[2],padx=9,pady=3)
        self.path.pack(side='left')
        self.button=tk.Button(header,text='측정 중지',command=self.toggle,fg='#ffffff',bg='#28567c',
                              activebackground='#38678e',activeforeground='white',font=self.typefaces[0],
                              relief='flat',bd=0,padx=12,pady=3)
        self.button.pack(side='right')
        strip=tk.Frame(root,bg='#101f31')
        strip.pack(fill='x',padx=14)
        self.lanes=[]
        self.details=[]
        self.strips=[]
        self.trace=()
        for i,label in enumerate(('Bluetooth 수신','가상 CE','Windows 기본 출력')):
            strip.columnconfigure(i,weight=1,uniform='path')
            box=tk.Frame(strip,bg='#1b354e')
            box.grid(column=i,row=0,sticky='ew',padx=3)
            tk.Label(box,text=label,anchor='w',fg='#c6ddf5',bg='#1b354e',font=self.typefaces[0]).pack(
                fill='x',padx=10,pady=(6,0))
            lane=tk.Label(box,anchor='w',bg='#1b354e',font=self.typefaces[2])
            lane.pack(fill='x',padx=10,pady=(1,4))
            self.lanes.append(lane)
            bar=tk.Canvas(box,bg='#1b354e',height=16,highlightthickness=0,width=150,bd=0)
            bar.pack(fill='x',padx=11)
            cells=[bar.create_rectangle(0,0,0,0,width=0) for _ in range(20)]
            self.strips.append((bar,cells))
            bar.bind('<Configure>',lambda event,k=i:self.paint(k))
            detail=tk.Label(box,anchor='w',fg='#c6ddf5',bg='#1b354e',font=self.typefaces[0])
            detail.pack(fill='x',padx=10,pady=(5,8))
            self.details.append(detail)
        self.rows=()
        self.selection=None
        self.protection=None
        self.summary=tk.Label(root,anchor='w',fg='#ddeafb',bg='#101f31',font=self.typefaces[0])
        self.summary.pack(fill='x',padx=16,pady=(9,4))
        self.chart=tk.Canvas(root,bg='#162e45',height=74,bd=0,highlightthickness=0)
        self.chart.pack(fill='x',padx=16)
        self.columns=[]
        for lane,label in enumerate(('BT','CE','출력')):
            self.chart.create_text(10,13+24*lane,text=label,font=self.typefaces[0],anchor='w',fill='#c6ddf5')
            self.columns.append([self.chart.create_rectangle(0,0,0,0,width=0) for _ in range(Recent.limit)])
        self.marker=self.chart.create_rectangle(0,0,0,0,width=2,outline='#ffffff',state='hidden')
        self.chart.bind('<Configure>',lambda _:self.draw_recent())
        self.chart.bind('<Button-1>',self.select)
        root.bind('<Escape>',lambda _:self.select(None))
        self.key=tk.Label(root,anchor='w',fg='#adc5df',bg='#101f31',font=self.typefaces[0],
                          text='왼쪽부터 시간순     ·     초록  동시 신호     ·     노랑  수신만     ·     파랑  출력만')
        self.key.pack(fill='x',padx=16,pady=(6,0))
        self.note=tk.Label(root,anchor='w',fg='#cce2f7',bg='#101f31',font=self.typefaces[0])
        self.note.pack(fill='x',padx=16,pady=(3,8))
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.begin()
        if self.watch:
            self.check_receiver()

    def check_receiver(self):
        self.guard_task=None
        if not self.watch or self.expired:
            return
        try:
            valid=self.watch()
        except OSError:
            valid=False
        if valid is not True:
            self.expired=True
            self.stop('연결 종료','이 연결의 측정을 종료했습니다. 다시 연결한 뒤 음향 경로를 여세요.')
            self.button.configure(state='disabled')
            self.guard_task=self.root.after(950,self.close)
            return
        self.guard_task=self.root.after(120,self.check_receiver)

    def select(self,event):
        width=self.chart.winfo_width()-54
        index=-1
        if event is not None and 50<=event.x<50+width:
            index=(event.x-50)*Recent.limit//width+len(self.rows)-Recent.limit
        key=self.rows[index][0] if 0<=index<len(self.rows) else None
        self.selection=None if self.selection==key else key
        self.draw_recent()

    def draw_recent(self):
        if self.selection is not None and not any(t==self.selection for t,_ in self.rows):
            self.selection=None
        self.summary.configure(text=self.protection or summary_text(self.rows,self.selection))
        self.chart.itemconfigure(self.marker,state='hidden')
        width=self.chart.winfo_width()-54
        if width<120:
            return
        for i in range(Recent.limit):
            x=50+i*width//Recent.limit
            right=50+(i+1)*width//Recent.limit
            j=i+len(self.rows)-Recent.limit
            end,trace=self.rows[j] if j>=0 else (None,())
            if end is not None and end==self.selection:
                self.chart.coords(self.marker,x,1,right-1,73)
                self.chart.itemconfigure(self.marker,state='normal')
            for lane,cells in enumerate(self.columns):
                n,miss=lane_summary(trace,lane)
                color=('#233e55' if not trace else '#405c73' if not n else
                       '#77edc2' if not miss else '#79c6ff' if lane==2 else '#ffcf77')
                y=22+24*lane
                self.chart.coords(cells[i],x+2,y-3-15*n//20,right-3,y)
                self.chart.itemconfigure(cells[i],fill=color)

    def paint(self,lane):
        bar,cells=self.strips[lane]
        width=bar.winfo_width()
        if width<80:
            return
        for i,item in enumerate(cells):
            value=self.trace[i] if self.trace else 0
            active=value & (1<<lane)
            simultaneous=(value&4) and (value&3)
            top=2 if active else 6
            colour=('#345069' if not active else '#77edc2' if simultaneous else
                    '#79c6ff' if lane==2 else '#ffcf77')
            bar.coords(item,width*i//20,top,width*(i+1)//20-2,16-top)
            bar.itemconfigure(item,fill=colour)

    def show(self,title,note,result=None,trace=(),rows=(),*,protection=None):
        self.protection=protection
        self.rows=rows if result else ()
        self.draw_recent()
        self.trace=trace if result else ()
        for i,detail in enumerate(self.details):
            detail.configure(text=path_detail(result,i))
            self.paint(i)
        label,tint=route_label(self.trace) if self.trace else ('','#cbdbed')
        self.path.configure(text=label,fg=tint,bg='#1b354e' if label else '#101f31')
        self.subtitle.configure(text=title)
        self.note.configure(text=note)
        for key,lane in zip(('bt','ce','device'),self.lanes,strict=True):
            n=result[key] if result else None
            if n is None:
                text,color='—','#a9c0d5'
            elif n>=2:
                text,color=f'신호 감지    {n} / 20','#77edc2'
            elif n==1:
                text,color='순간 신호    1 / 20','#ffdb96'
            else:
                text,color='신호 없음    0 / 20','#cbdbed'
            lane.configure(text=text,fg=color)
        self.changed=monotonic()

    def begin(self):
        self.show('출력 확인 중','현재 재생 중인 소리의 신호만 확인합니다. 녹음하거나 음량을 바꾸지 않습니다.')
        self.task=self.root.after(20,self.tick)

    def show_unavailable(self,notice):
        lane,reason=notice
        label=('BT 수신','가상 CE','기본 출력')[lane]
        issue={'missing':'세션 없음','multiple':'여러 세션','expired':'세션 만료','changed':'출력 변경','replaced':'세션 변경'}[reason]
        note=('휴대폰의 Bluetooth 음악 출력과 Windows BT 수신 연결을 확인하세요.',
              '가상 CE의 음향 출력을 확인하세요. 안내음이 시작되면 다시 측정합니다.',
              'Windows 출력 장치나 오디오 서비스가 바뀌었습니다. 새 연결을 확인합니다.')[lane]
        if reason=='replaced':
            note=label+' 연결이 바뀌었습니다. 새 연결에서 신호를 다시 확인합니다.'
        if reason=='multiple':
            note='같은 경로에 여러 세션이 있습니다. Windows 볼륨 믹서에서 재생 앱을 확인하세요.'
        self.show('경로 확인 중',note,protection='이전 측정값을 지웠습니다. 경로가 확인되면 자동으로 다시 측정합니다.')
        self.path.configure(text=label+' · '+issue,fg='#ffdb96',bg='#1b354e')
        self.lanes[lane].configure(text=issue,fg='#ffdb96')

    def show_protection(self,notice):
        if notice is None:
            self.show('음량 확인','기본 출력이나 앱의 음량을 확인할 수 없습니다. Windows 믹서를 확인하세요.')
            return
        lane,reason=notice
        label=('BT 수신','가상 CE','기본 출력')[lane]
        issue={'mute':'음소거','zero':'음량 0','invalid':'음량 확인 필요'}[reason]
        location=('Windows 볼륨 믹서에서 Bluetooth 수신 음량을 확인하세요.',
                  'Windows 볼륨 믹서에서 가상 CE 앱 음량을 확인하세요.',
                  'Windows 소리 설정에서 기본 출력 장치의 음량을 확인하세요.')[lane]
        self.show('음량 확인',location,
                  protection='측정 보류   ·   음량 설정은 그대로 유지됩니다. 상태가 바뀌면 자동으로 다시 측정합니다.')
        self.path.configure(text=label+' · '+issue,fg='#ffdb96',bg='#1b354e')
        self.lanes[lane].configure(text=issue,fg='#ffdb96')

    def tick(self):
        from time import strftime
        self.task=None
        delay=55
        try:
            if self.observer is None:
                self.observer=Monitor(self.pid)
            result=self.observer.poll()
            if result is not None:
                self.show('최근 20회 측정   ·   '+strftime('%H:%M:%S'),hint(result,self.observer.rows),result,self.observer.trace,
                          self.observer.rows)
            elif monotonic()-self.changed>4:
                self.show('다시 확인 중','출력 신호를 다시 측정합니다.')
        except ProcessLookupError:
            self.stop('연결 종료','기존 수신기가 닫혔습니다. 다시 연결한 뒤 측정을 시작하세요.')
            return
        except Unavailable as error:
            self.show_unavailable(error.notice)
            delay=3000
        except Protected as error:
            self.show_protection(error.notice)
            delay=2000
        except Exception:
            self.show('경로 확인 필요','실폰 창의 BT 연결과 Windows 기본 출력 기기를 확인하세요.')
            delay=3000
        self.task=self.root.after(delay,self.tick)

    def stop(self,title,note):
        self.active=False
        if self.task is not None:
            self.root.after_cancel(self.task)
            self.task=None
        if self.observer is not None:
            self.observer.close()
        self.observer=None
        self.button.configure(text='측정 시작')
        self.show(title,note)

    def toggle(self):
        if self.expired:
            return
        if self.active:
            self.stop('측정 중지','음악 재생과 실폰 연결은 그대로 유지됩니다.')
        else:
            self.active=True
            self.button.configure(text='측정 중지')
            self.begin()

    def close(self):
        if self.guard_task is not None:
            self.root.after_cancel(self.guard_task)
            self.guard_task=None
        self.stop('','')
        self.root.destroy()


if __name__=='__main__':
    import sys
    import tkinter as tk
    if not __debug__ or len(sys.argv)>2:
        raise ValueError('optional owner PID only')
    owner=int(sys.argv[1]) if len(sys.argv)==2 else None
    if owner is not None and owner<=0:
        raise ValueError('invalid owner')
    import os
    watch=os.environ.get('OASIS_LEVELS_OWNER95')
    plan=os.environ.get('OASIS_LEVELS_PLAN95')
    if watch is not None and (not owner or watch!=str(owner) or plan not in PLANS or not receiver_open()):
        raise SystemExit(1)
    window=tk.Tk()
    panel=Panel(window,owner,receiver_open if watch else None,plan)
    if owner:
        window.after(80,place_panel,window,owner)
    window.mainloop()
