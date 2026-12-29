"""Exercise the real Tk control wiring in a hidden window, without a guest or phone."""
from pathlib import Path
from threading import Event
import tkinter as tk
from unittest.mock import patch

import oasis90_drive as operator


def test_button(edition='bt-pcm'):
    requests, status = [], []
    done = Event()
    test = tk.Tk()
    test.withdraw()

    def machine(edition, messages, *unused):
        def repair(*, sound):
            requests.append(sound)
            messages.put(('bt_repair', 'recovered'))
            messages.put(('bt_control', repair))
            return True
        messages.put(('bt_control', repair))
        messages.put(('receiver', True))
        messages.put(('route', 'BT 음악  ·  USB 안내'))
        messages.put(('host_gl', ('hardware',)))
        if edition == 'bt-fast':
            messages.put(('codec92', 'AA PC'))
        done.wait(5)

    def exercise():
        children = [c for frame in test.winfo_children() for c in frame.winfo_children()]
        buttons = {b.cget('text'): b for b in children if isinstance(b, tk.Button)}
        labels = [b for b in children if isinstance(b, tk.Label)]
        retry, repair = (buttons[k] for k in ('BT 재연결', '소리 복구'))
        if repair.cget('state') == 'disabled':
            test.after(35, exercise)
            return
        label = 'GPU 지도  ·  ' + ('AA PC' if edition == 'bt-fast' else 'AA SW')
        assert any(l.cget('text') == label for l in labels)
        status.append((retry.cget('state'), repair.cget('state')))
        repair.invoke()
        status.append((retry.cget('state'), repair.cget('state')))
        retry.invoke()

        def finish():
            status.append((retry.cget('state'), repair.cget('state')))
            status.append(any(l.cget('text') == operator.REPAIR_NOTES['recovered'] for l in labels))
            test.after_cancel(watchdog)
            done.set()

        test.after(125, finish)

    test.after(200, exercise)
    watchdog = test.after(3000, test.destroy)
    with patch.object(operator, 'machine', machine), patch.object(tk, 'Tk', return_value=test), \
            patch.object(operator, 'WORK', Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch(edition)
        finally:
            done.set()
    assert requests == [True], (requests,status)
    assert status == [('normal', 'normal'), ('disabled','disabled'), ('normal','normal'), True], status


def test_standby(edition='bt-ready'):
    test = tk.Tk()
    test.withdraw()
    calls = []
    done = Event()
    seen = []

    def machine(edition, messages, *unused):
        def connect():
            calls.append(1)
            if len(calls) == 1:
                messages.put(('usb', '실폰 창이 열려 있습니다. 기존 창을 사용하세요.'))
                messages.put(('standby', connect))
            else:
                messages.put(('standby', None))
        messages.put(('standby', connect))
        done.wait(5)

    def inspect(step):
        buttons = [c for frame in test.winfo_children() for c in frame.winfo_children()
                   if isinstance(c, tk.Button) and c.cget('text') in ('폰 연결','USB 재연결')]
        button, = buttons
        seen.append((button.cget('text'), button.cget('state'), '폰 연결 대기' in test.title()))
        if step < 2:
            button.invoke()
            button.invoke()
            test.after(100, inspect, step+1)
        else:
            test.after_cancel(watchdog)
            done.set()

    test.after(200, inspect, 0)
    watchdog = test.after(3000, test.destroy)
    with patch.object(operator, 'machine', machine), patch.object(tk, 'Tk', return_value=test), \
            patch.object(operator, 'WORK', Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch(edition)
        finally:
            done.set()
    assert seen == [('폰 연결','normal',True)]*2 + [('USB 재연결','normal',False)], seen
    assert len(calls) == 2


def test_route_lifetime():
    test = tk.Tk()
    test.withdraw()
    done = Event()
    channel = []
    seen = []
    retries = []

    def reconnect(**kwargs):
        retries.append(kwargs)
        channel[0].put(('bt_control',reconnect))
        return True

    def machine(edition,messages,*unused):
        channel.append(messages)
        messages.put(('receiver',True))
        messages.put(('route','BT 음악  ·  USB 안내'))
        messages.put(('projection_active',True))
        messages.put(('bt_control',reconnect))
        messages.put(('bt_repair','checking'))
        messages.put(('bt_repair','signal'))
        done.wait(5)

    def step(i):
        if not channel:
            test.after(30,step,i)
            return
        labels = [c.cget('text') for f in test.winfo_children() for c in f.winfo_children()
                  if isinstance(c,tk.Label)]
        seen.append([s for s in labels if s.endswith(' · USB 안내')])
        if i==0:
            assert operator.REPAIR_NOTES['signal'] in labels
        if i:
            assert operator.REPAIR_NOTES['signal'] not in labels
        if i==3:
            assert operator.BT_LOST in labels
        if i in (4,6):
            assert operator.BT_READY in labels and operator.BT_LOST not in labels
        if i==5:
            assert operator.BT_OPEN_NOTES['denied'] in labels
        send = channel[0].put
        if i==0:
            test.after(700,step,1)
        elif i==1:
            send(('bt_repair','quiet'))
            test.after(120,step,2)
        elif i==2:
            send(('receiver',False))
            send(('bt_repair','recovered'))
            test.after(120,step,3)
        elif i==3:
            retry,=[c for f in test.winfo_children() for c in f.winfo_children()
                    if isinstance(c,tk.Button) and c.cget('text')=='BT 재연결']
            retry.invoke()
            retry.invoke()
            assert retries==[dict(sound=False,closed=True)]
            send(('receiver',True))
            test.after(120,step,4)
        elif i==4:
            send(('bt_open','denied'))
            send(('receiver',False))
            test.after(120,step,5)
        elif i==5:
            send(('bt_open','accepted'))
            send(('receiver',True))
            test.after(120,step,6)
        else:
            test.after_cancel(watchdog)
            done.set()

    test.after(160,step,0)
    watchdog = test.after(3600,test.destroy)
    with patch.object(operator,'machine',machine), patch.object(tk,'Tk',return_value=test), \
            patch.object(operator,'SIGNAL_MS',500), \
            patch.object(operator,'WORK',Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch('bt-fast')
        finally:
            done.set()
    assert seen == [[s+' · USB 안내'] for s in
                    ('BT 신호 확인','BT 연결됨','BT 신호 없음','BT 미연결','BT 연결됨',
                     'BT 미연결','BT 연결됨')], seen


def test_output_button():
    from unittest.mock import Mock
    from oasis92_levels import Panel, signals
    test=tk.Tk()
    test.withdraw()
    probe=Panel(test,None)
    probe.show('test','',signals([(1,0,1)]*20))
    assert [lane.cget('text') for lane in probe.lanes]==[
        '신호 감지    20 / 20','신호 없음    0 / 20','신호 감지    20 / 20']
    probe.button.invoke()
    assert probe.task is None and not probe.active and probe.observer is None
    assert all(l.cget('text')=='—' for l in probe.lanes)
    probe.button.invoke()
    assert probe.active and probe.task is not None
    probe.close()

    test=tk.Tk()
    test.withdraw()
    done=Event()
    channel=[]
    child=Mock()
    child.poll.return_value=None
    counts=[]

    def machine(edition,messages,*unused):
        channel.append(messages)
        messages.put(('receiver',True))
        messages.put(('route','BT 음악  ·  USB 안내'))
        done.wait(5)

    def step(n):
        if not channel:
            test.after(30,step,n)
            return
        label,=[c for f in test.winfo_children() for c in f.winfo_children()
                if isinstance(c,tk.Label) and c.cget('text').endswith(' · USB 안내')]
        if n==2:
            assert label.cget('state')=='disabled'
        else:
            assert label.cget('state')=='normal'
            assert label.bind('<Return>') and label.bind('<space>')
        # A withdrawn window cannot receive physical events. Invoke the
        # actual registered command just as Button.invoke() does.
        handler=label.bind('<ButtonRelease-1>')
        assert handler==label.bind('<Return>')==label.bind('<space>')
        label.tk.call(handler)
        counts.append(start.call_count)
        if n==1:
            channel[0].put(('receiver',False))
        if n==2:
            test.after_cancel(watchdog)
            done.set()
        else:
            test.after(150,step,n+1)

    test.after(200,step,0)
    watchdog=test.after(3700,test.destroy)
    with patch.object(operator,'machine',machine), patch.object(tk,'Tk',return_value=test), \
            patch('oasis92_levels.start_for_desktop',return_value=child) as start, \
            patch.object(operator,'WORK',Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch('bt-rows')
        finally:
            done.set()
    assert counts==[1,1,1],counts
    start.assert_called_once_with(operator.os.getpid())


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    import gc
    import sys
    errors = []
    original_destroy = tk.Tk.destroy
    def check_shutdown(root):
        pending = root.tk.call('after','info')
        if pending:
            errors.append(('callbacks at close',pending))
        original_destroy(root)
    with patch.object(sys, 'unraisablehook', lambda exc: errors.append(str(exc.exc_value))), \
            patch.object(tk.Tk, 'destroy', check_shutdown):
        for fn, args in ((test_button, ()),(test_button, ('bt-fast',)),(test_standby, ()),
                         (test_standby, ('bt-uyvy',)),(test_standby, ('bt-rows',)),(test_route_lifetime, ()),
                         (test_output_button, ())):
            fn(*args)
            # Retire each test's own withdrawn mock root on its Tk owner too.
            gc.collect()
            assert not errors, errors
            print(fn.__name__, *args, 'passed', flush=True)
