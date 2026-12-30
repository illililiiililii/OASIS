"""Exercise protected meter UI within a private invisible Tk process."""
import ctypes
from ctypes.wintypes import DWORD,HWND
import json
import os
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import Mock

from oasis92_levels import Panel,Protected,VolumeNotice,PathNotice,Unavailable,signals

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'


def capture(root,path):
    # Only this test's own off-screen client. Never read the desktop.
    from PIL import ImageGrab
    u=ctypes.windll.user32
    h=root.winfo_id()
    pid=DWORD()
    assert h and u.GetWindowThreadProcessId(HWND(h),ctypes.byref(pid)) and pid.value==os.getpid()
    assert root.attributes('-alpha')==0 and root.winfo_width()==800 and root.winfo_height()==346
    frame=ImageGrab.grab(window=h)
    assert frame.size==(800,346) and len(frame.getcolors(10000) or ())>50
    with path.open('xb')as f:
        frame.save(f,'PNG')


def check(number):
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('isolated synthetic UI only')
    folder=ROOT/('meter96-'+number)
    assert folder.resolve()==folder
    folder.mkdir(exist_ok=False)
    root=tk.Tk()
    root.withdraw()
    view=Panel(root,None)
    try:
        root.after_cancel(view.task)
        view.task=None
        root.attributes('-alpha',0)
        root.overrideredirect(True)
        root.geometry('800x346+30000+30000')
        root.deiconify()
        root.update()
        ok=signals([(1,0,1)]*20)
        def tick(result):
            view.observer=Mock(trace=(5,)*20,rows=((1,(5,)*20),))
            view.observer.poll.side_effect=[result]
            view.tick()
            root.after_cancel(view.task)
            view.task=None
            root.update()
        width=0
        for lane in range(3):
            for issue in ('mute','zero','invalid'):
                tick(ok)
                assert view.trace==(5,)*20 and view.rows
                tick(Protected(VolumeNotice(lane,issue)))
                assert not view.trace and not view.rows and view.selection is None
                view.select(None)
                view.draw_recent()
                assert '측정 보류' in view.summary.cget('text')
                assert view.subtitle.cget('text')=='음량 확인'
                assert view.lanes[lane].cget('text') in view.path.cget('text')
                assert all(row.cget('text')=='—' for i,row in enumerate(view.lanes) if i!=lane)
                assert all(row.cget('text')=='—' for row in view.details)
                for widget in (view.path.master,view.note,view.summary):
                    width=max(width,widget.winfo_reqwidth()+32)
                assert width<=675
                if issue==('mute','zero','mute')[lane]:
                    capture(root,folder/f'lane{lane}.png')
        sessions=[PathNotice(k,r) for k in range(2)for r in ('missing','multiple','expired','replaced')]
        sessions.append(PathNotice(2,'changed'))
        for notice in sessions:
            tick(ok)
            view.selection=1
            tick(Unavailable(notice))
            assert view.selection is None and not view.trace and not view.rows
            assert view.subtitle.cget('text')=='경로 확인 중'
            assert '이전 측정값' in view.summary.cget('text')
            assert view.lanes[notice.lane].cget('text') in view.path.cget('text')
            assert all(row.cget('text')=='—' for i,row in enumerate(view.lanes) if i!=notice.lane)
            assert all(row.cget('text')=='—' for row in view.details)
            for widget in (view.path.master,view.note,view.summary):
                width=max(width,widget.winfo_reqwidth()+32)
            assert width<=675
            if notice.reason in ('missing','changed'):
                capture(root,folder/f'path{notice.lane}.png')
        tick(ok)
        assert view.path.cget('text')=='BT와 기본 출력'
        assert '측정 보류' not in view.summary.cget('text')
        view.toggle()
        assert not view.rows and not view.trace and not view.path.cget('text')
        print(json.dumps(dict(states=9,session_states=len(sessions),max_width=width,recovered=True)))
    finally:
        view.close()


if __name__=='__main__':
    check(*sys.argv[1:])
