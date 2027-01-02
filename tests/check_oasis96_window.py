"""One visible R17P menu-installed CE window. No provisioning or desktop automation."""
from hashlib import sha256
from pathlib import Path
from time import monotonic
import os
import sys

from oasis90_drive import launch, R17P_TEST, metric

# Stable visible left part of the home AA button, clear of the volume popup.
HOME_BUTTON='4b02a354ff8ad357d5df7b1348662686ddf5940b7b98b31d8fc9842a646572fc'


def home(frame):
    return (frame is not None and frame.size==(800,480) and frame.mode=='RGB'
            and sha256(frame.crop((558,13,608,49)).tobytes()).hexdigest()==HOME_BUTTON)


class Visit:
    def __init__(self,folder):
        self.folder=folder
        self.point=None
        self.accepted=self.ready=self.claimed=self.waiting=False
        self.requested=self.tapped=self.done=False
        self.next_at=0
        self.count=0

    def observe(self,kind,data):
        if self.done:return
        if kind=='standby':
            self.waiting=data is not None
            if self.requested:
                if self.waiting:
                    self.stop('claim declined')
                else:
                    self.claimed=True
                    self.next_at=monotonic()+2
        if kind=='consent':self.point=data
        if kind=='navigation_ready':self.ready=True
        if kind=='projection_active' and data:self.stop('projection active')
        if kind=='fault' and self.tapped:
            self.capture('fault')
            if '인증서 미등록' in data:metric('R17P observed unregistered receiver')

    def start(self,root,closing,frame,button,pointer):
        self.root,self.closing,self.frame,self.usb,self.pointer=root,closing,frame,button,pointer
        for event in ('<ButtonPress>','<KeyPress>'):
            root.bind_all(event,lambda e:self.stop('manual control'),add='+')
        self.until=monotonic()+1050
        root.after(250,self.poll)

    def stop(self,reason):
        if not self.done:metric('R17P visit',reason)
        self.done=True

    def capture(self,name):
        frame=self.frame()
        target=self.folder/(name+'.png')
        if frame is not None and not target.exists():
            with target.open('xb') as stream:frame.save(stream,format='PNG')

    def tap(self,point):
        self.pointer.press(point,False)
        self.pointer.release(point)

    def poll(self):
        if self.done or self.closing.is_set():return
        now=monotonic()
        if now>self.until:return self.stop('deadline')
        if now>=self.next_at:
            if self.point and not self.accepted and self.frame() is not None:
                if self.point not in ((400,390),(400,420)):return self.stop('unknown consent')
                self.accepted=True
                self.capture('consent')
                self.tap(self.point)
                self.next_at=now+3
                metric('R17P consent tapped')
            elif self.ready and self.accepted and not self.requested and self.waiting and home(self.frame()):
                if str(self.usb['state'])=='normal':
                    self.capture('home')
                    self.requested=True
                    self.usb.invoke()
                    metric('R17P phone request')
            elif self.claimed and not self.tapped and home(self.frame()):
                self.tapped=True
                self.tap((587,31))
                self.next_at=now+6
                metric('R17P home AA tapped')
            elif self.tapped:
                self.count+=1
                self.capture('screen-%02d'%self.count)
                if self.count==15:return self.stop('observe complete')
                self.next_at=now+8
        self.root.after(250,self.poll)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]!=['--one-approved-phone'] or os.getenv('OASIS95_INSTALLED'):
        raise ValueError('explicit menu-installed phone test required')
    dest=Path(__file__).resolve().parents[2]/'Workspace/astra96/R17P-first-window'
    if dest.resolve()!=dest:raise ValueError('fixed PC folder required')
    dest.mkdir()
    launch(R17P_TEST,installed_test=Visit(dest))
