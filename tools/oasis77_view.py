"""One read-only PC viewer. Follow existing CE snapshots without touching guest timing."""
import json
from pathlib import Path
import sys
import tkinter as tk
from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parents[2]/'Workspace'


def main():
    state = ROOT/'astra77/view.json'
    win = tk.Tk()
    win.title('OASIS 77   ·   가상 CE 시험')
    win.configure(bg='#101b2a')
    win.resizable(False,False)
    def line(color, size=11, bold=False):
        label=tk.Label(win,anchor='w',bg='#101b2a',fg=color,
                       font=('Malgun Gothic',size,'bold' if bold else 'normal'))
        label.pack(fill='x',padx=14,pady=3)
        return label
    title=line('#e9f1fb',14,True)
    box=tk.Canvas(win,width=800,height=480,bg='#14263a',highlightthickness=0)
    box.pack(padx=12,pady=4)
    marker=box.create_image(0,0,anchor='nw')
    status=line('#91dcff')
    item=line('#ecf1f9')
    todo=line('#c6d4ec')
    trail=line('#9aacbe',9)
    last=None
    def poll():
        nonlocal last
        try:
            data=json.loads(state.read_bytes())
            tag=data['tag']
            if not tag.isalnum():
                raise ValueError()
            title.config(text='OASIS 77     /     '+data['task'])
            item.config(text=data['result'])
            todo.config(text='다음    '+data['next'])
            folder=ROOT/'astra62'/tag
            screens=list(folder.glob('before*.png'))
            pic=folder/'lcd.png' if data['live'] else folder/data['frame']
            if pic.parent!=folder or pic.suffix!='.png':
                raise ValueError()
            info=pic.stat()
            stamp=(pic,info.st_mtime_ns)
            if stamp!=last:
                with Image.open(pic) as im:
                    if im.size!=(800,480):raise ValueError()
                    frame=ImageTk.PhotoImage(im)
                box.itemconfigure(marker,image=frame)
                box.frame=frame
                last=stamp
            status.config(text=('진행 중   ·   현재 가상 LCD' if data['live'] else '검증 기록   ·   저장된 CE 화면')+
                         f'     /     {tag}     /     화면 기록 {len(screens)}장')
            trail.config(text='읽기 전용     ·     차량 연결 없음     ·     창을 닫아도 자동 시험은 계속됩니다.')
        except (OSError,ValueError,KeyError):
            status.config(text='다음 화면 대기 중   ·   이전 화면 유지')
        win.after(1200,poll)
    poll()
    win.mainloop()


if __name__=='__main__':
    main()
