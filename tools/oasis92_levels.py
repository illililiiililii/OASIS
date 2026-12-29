"""Read-only PC audio path. No playback, recording, USB access or mixer writes."""
from pathlib import Path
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


def pick(sessions,owner,service):
    speakers=[s for s in sessions if s.ProcessId==owner]
    sinks=[s for s in sessions if s.ProcessId==service and s.DisplayName.endswith(' A2DP SNK)')]
    if not owner or not service or owner==service or len(speakers)!=1 or len(sinks)!=1:
        raise ValueError('unique CE and sink sessions required')
    pair=(sinks[0],speakers[0])
    if not all(s.InstanceIdentifier and s.State in (0,1) for s in pair):
        raise ValueError('expired audio session')
    return pair


class Protected(ValueError):
    pass


def identity(endpoint,pair):
    def valid(volume,level):
        return not volume.GetMute() and 0<level<=1
    if (not endpoint.id or not valid(endpoint.EndpointVolume,endpoint.EndpointVolume.GetMasterVolumeLevelScalar())
            or any(not valid(s.SimpleAudioVolume,s.SimpleAudioVolume.GetMasterVolume()) for s in pair)):
        raise Protected('protected output')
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
    from pycaw.utils import AudioUtilities, AudioDevice, AudioSession, IAudioSessionControl2, EDataFlow, ERole
    if not owner.is_running() or not receiver.is_running():
        raise ProcessLookupError('receiver gone')
    service=psutil.win_service_get('Audiosrv').pid()
    # Use one endpoint for both lookups. Do not load icon, friendly name
    # or the rest of the property store at every boundary.
    endpoint=AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(
        EDataFlow.eRender.value,ERole.eMultimedia.value)
    device=AudioDevice(endpoint.GetId(),endpoint.GetState(),{},endpoint)
    sessions=device.AudioSessionManager.GetSessionEnumerator()
    candidates=[]
    for i in range(sessions.GetCount()):
        control=sessions.GetSession(i).QueryInterface(IAudioSessionControl2)
        if control.GetProcessId() in (owner.pid,service):
            candidates.append(AudioSession(control))
    pair=pick(candidates,owner.pid,service)
    return (service,identity(device,pair)),device,pair


def open_meters(owner,receiver):
    from pycaw.api.endpointvolume import IAudioMeterInformation as Meter
    import comtypes
    key,device,pair=current(owner,receiver)
    master=device._dev.Activate(Meter._iid_,comtypes.CLSCTX_ALL,None).QueryInterface(Meter)
    bt,ce=(s._ctl.QueryInterface(Meter) for s in pair)
    return key,(bt,ce,master)


class Window:
    """Each observation is independent. Never combine two endpoint lifetimes."""
    def __init__(self,owner,receiver):
        self.pair=(owner,receiver)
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
            if current(*self.pair)[0]!=self.key:
                raise ValueError('device changed')
            if not .75<=monotonic()-self.since<=3:
                raise ValueError('sample timing')
        except Exception:
            self.reset()
            raise
        row=timeline(self.samples)
        self.reset()
        self.trace=row
        return result


def hint(counts):
    gaps=[label for key,label in (('bt','BT'),('ce','가상 CE'))
          if counts[key]-counts[key+'_out']>=2]
    if gaps:
        return ' · '.join(gaps)+' 신호가 있을 때 기본 출력이 비는 구간이 있습니다. Windows 믹서를 확인하세요.'
    if counts['both_out']>=2:
        return 'BT와 가상 CE 신호가 기본 출력과 함께 감지됐습니다.'
    if counts['bt_out']>=2:
        return 'BT와 기본 출력에 신호가 있습니다. 들리지 않으면 출력 기기를 확인하세요.'
    if counts['bt']>=2:
        return 'BT 수신 중입니다. Windows 기본 출력과 믹서를 확인하세요.'
    if counts['ce_out']>=2:
        return '가상 CE와 기본 출력에 신호가 있습니다. 음악은 휴대폰의 BT 출력을 확인하세요.'
    if counts['device']>=2:
        return '기본 출력에 신호가 있습니다. BT 음악과 가상 CE 출력은 확인되지 않았습니다.'
    return '재생 중에도 조용하면 휴대폰의 출력 기기와 재생 상태를 확인하세요.'

def start_for_desktop(owner):
    import os
    from subprocess import Popen, CREATE_NO_WINDOW
    import sys
    env=os.environ.copy()
    env['PYTHONPATH']=str(ROOT.parent.parent/'Workspace/astra72/monitor')
    return Popen([str(Path(sys.executable).with_name('pythonw.exe')),'-B','-s',str(Path(__file__).resolve()),
                  str(owner)],env=env,creationflags=CREATE_NO_WINDOW,cwd=ROOT.parent)


class Panel:
    def __init__(self,root,owner):
        import tkinter as tk
        from tkinter import font
        self.root=root
        self.pid=owner
        self.task=self.observer=None
        self.active=True
        self.changed=0
        root.title('OASIS 90   ·   음향 경로   |   Windows')
        root.configure(bg='#101f31')
        root.resizable(True,False)
        root.minsize(675,232)
        root.geometry('800x232')
        self.typefaces=[font.Font(root=root,family='Malgun Gothic',size=-size,weight=weight)
                        for size,weight in ((14,'normal'),(19,'bold'),(15,'bold'))]
        header=tk.Frame(root,bg='#101f31')
        header.pack(fill='x',padx=16,pady=(10,7))
        tk.Label(header,text='음향 경로',fg='#ffffff',bg='#101f31',font=self.typefaces[1]).pack(side='left')
        self.subtitle=tk.Label(header,fg='#adc5df',bg='#101f31',font=self.typefaces[0])
        self.subtitle.pack(side='left',padx=12)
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
        self.key=tk.Label(root,anchor='w',fg='#adc5df',bg='#101f31',font=self.typefaces[0],
                          text='왼쪽부터 시간순     ·     초록  동시 신호     ·     노랑  수신만     ·     파랑  출력만')
        self.key.pack(fill='x',padx=16,pady=(6,0))
        self.note=tk.Label(root,anchor='w',fg='#cce2f7',bg='#101f31',font=self.typefaces[0])
        self.note.pack(fill='x',padx=16,pady=(3,8))
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.begin()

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

    def show(self,title,note,result=None,trace=()):
        self.trace=trace if result else ()
        for i,detail in enumerate(self.details):
            detail.configure(text=path_detail(result,i))
            self.paint(i)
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

    def tick(self):
        from time import strftime
        self.task=None
        delay=55
        try:
            if self.observer is None:
                self.observer=Window(*locate(self.pid))
            result=self.observer.poll()
            if result is not None:
                self.show('최근 20회 측정   ·   '+strftime('%H:%M:%S'),hint(result),result,self.observer.trace)
            elif monotonic()-self.changed>4:
                self.show('다시 확인 중','출력 신호를 다시 측정합니다.')
        except ProcessLookupError:
            self.stop('연결 종료','기존 수신기가 닫혔습니다. 다시 연결한 뒤 측정을 시작하세요.')
            return
        except Protected:
            self.show('음량 확인','기본 출력이나 앱이 음소거 또는 음량 0입니다. Windows 믹서를 확인하세요.')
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
        self.observer=None
        self.button.configure(text='측정 시작')
        self.show(title,note)

    def toggle(self):
        if self.active:
            self.stop('측정 중지','음악 재생과 실폰 연결은 그대로 유지됩니다.')
        else:
            self.active=True
            self.button.configure(text='측정 중지')
            self.begin()

    def close(self):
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
    window=tk.Tk()
    panel=Panel(window,owner)
    window.mainloop()
