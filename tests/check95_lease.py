"""Exercise desktop pipe loss on Windows pythonw. No CE, COM or phone required."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import oasis92_levels as levels


def observe(directory,mode):
    import tkinter as tk
    owner=int(sys.argv[1])
    plan=os.environ['OASIS_LEVELS_PLAN95']
    assert os.environ['OASIS_LEVELS_OWNER95']==str(owner) and levels.receiver_open()
    root=tk.Tk()
    root.withdraw()
    panel=levels.Panel(root,owner,levels.receiver_open,plan)
    assert levels.PLANS[plan] in root.title()
    assert ('USB 안내' in root.title())==(plan=='external')
    root.after_cancel(panel.task)
    panel.task=None
    bits=(5,)*12+(6,)*8
    records=levels.signals([(1,0,1)]*12+[(0,1,1)]*8)
    panel.show('input','',records,bits,((1.,bits),))
    panel.selection=1.
    panel.draw_recent()
    assert panel.rows and panel.trace and panel.path.cget('text')
    if mode=='paused':
        panel.toggle()
        assert not panel.active
    def inspect():
        if not panel.expired:
            root.after(30,inspect)
            return
        panel.toggle()
        assert not panel.active and panel.task is None and panel.observer is None
        assert panel.button.cget('state')=='disabled'
        assert not panel.rows and not panel.trace and panel.selection is None
        assert panel.subtitle.cget('text')=='연결 종료' and not panel.path.cget('text')
        assert all(w.cget('text')=='—' for w in (*panel.lanes,*panel.details))
        (directory/'cleared').touch()
    root.after(30,inspect)
    root.after(8000,root.quit)
    (directory/'ready').touch()
    root.mainloop()
    assert (directory/'cleared').exists() and panel.guard_task is None


def run(mode,plan):
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        start=subprocess.Popen
        def launch(cmd,**kwargs):
            assert Path(cmd[0]).name=='pythonw.exe'
            assert Path(cmd[3])==Path(levels.__file__).resolve()
            cmd[3]=str(Path(__file__).resolve())
            kwargs['env'].update(OASIS_TEST_FOLDER95=tmp,OASIS_TEST_ACTION95=mode)
            return start(cmd,**kwargs)
        with patch.object(subprocess,'Popen',launch):
            child=levels.start_for_desktop(os.getpid(),plan=plan)
        with child:
            deadline=monotonic()+6
            while child.poll() is None and not (directory/'ready').exists() and monotonic()<deadline:
                sleep(.02)
            assert (directory/'ready').exists(),(directory/'error').read_text(encoding='utf8') if (directory/'error').exists() else 'startup'
            if mode=='unexpected':
                child.stdin.write(b'x')
                child.stdin.flush()
            else:
                child.stdin.close()
            t=monotonic()
            status=child.wait(timeout=6)
            assert status==0 and (directory/'cleared').exists(),(directory/'error').read_text(encoding='utf8') if (directory/'error').exists() else status
            print(mode,plan,round(monotonic()-t,3),'passed')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    if len(sys.argv)==2:
        import traceback
        folder=Path(os.environ['OASIS_TEST_FOLDER95'])
        try:
            observe(folder,os.environ['OASIS_TEST_ACTION95'])
        except Exception:
            (folder/'error').write_text(traceback.format_exc(),encoding='utf8')
            raise
    else:
        for state,source in (('active','external'),('paused','bt'),('unexpected','external')):
            run(state,source)
