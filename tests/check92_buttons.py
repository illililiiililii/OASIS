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
        if edition=='bt-status':
            assert 'PC52' in test.title() and '시스템 상태' in test.title()
        assert ('안내 포커스' in test.title()) == operator.navi_trial(edition)
        assert ('안내 출력 준비' in test.title()) == operator.prime_trial(edition)
        assert ('출력 버퍼 확인' in test.title()) == operator.ring_trial(edition)
        assert ('음악과 안내' in test.title()) == operator.combined_trial(edition)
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


def test_standby_repair():
    from threading import get_ident
    from oasis92_relink import Blocked
    test=tk.Tk()
    test.withdraw()
    done,release=Event(),Event()
    controls,calls,claims,seen=[],[],[],[]
    widths=[]
    owner=get_ident()
    def machine(edition,messages,*args):
        controls.append((messages,args[3]))
        def claim():
            claims.append(1)
            messages.put(('standby',None))
        messages.put(('standby',claim))
        done.wait(5)

    def recover(*,closing):
        calls.append(get_ident())
        if len(calls)==1:
            release.wait(2)
            raise Blocked('실폰 창이 USB를 사용 중입니다.')
        return 'returned'

    def step(i):
        if not controls:
            test.after(20,step,i)
            return
        messages,panel=controls[0]
        children=[c for f in test.winfo_children() for c in f.winfo_children()]
        buttons={c.cget('text'):c for c in children if isinstance(c,tk.Button)}
        labels=[c.cget('text') for c in children if isinstance(c,tk.Label)]
        usb=buttons['폰 연결' if i<4 else 'USB 재연결']
        repair=buttons['USB 복구']
        test.update_idletasks()
        if i<4:
            widths.append((repair.winfo_x(),usb.winfo_x(),test.winfo_reqwidth()))
        if i==0:
            messages.put(('heartbeat',(1000,0)))
        if i==1:
            messages.put(('heartbeat',(120000,50000)))
            messages.put(('navigation_ready',None))
        if i in (0,2):
            if i==2:
                assert '실폰 창이 USB를 사용 중입니다.' in labels
            assert repair.winfo_manager()=='pack'
            repair.invoke()
            repair.invoke()
            usb.invoke()
            assert not claims and usb.cget('state')==repair.cget('state')=='disabled'
        if i==1:
            release.set()
        if i==3:
            assert labels.count('일반 USB 확인  ·  폰 연결을 누르세요')==2
            assert not claims
            usb.invoke()
            repair.invoke()
        if i==4:
            assert not repair.winfo_manager() and usb.cget('state')=='normal'
            messages.put(('usb_session94',True))
            messages.put(('projection_active',True))
        if i==5:
            messages.put(('projection_active',False))
        if i in (5,6):
            assert usb.cget('state')=='disabled'
            usb.invoke()
            assert panel.empty()
        if i==6:
            messages.put(('usb_session94',False))
        seen.append(i)
        if i==7:
            assert usb.cget('state')=='normal' and not repair.winfo_manager()
            test.after_cancel(watchdog)
            done.set()
        else:
            test.after(125,step,i+1)
    test.after(250,step,0)
    watchdog=test.after(4000,test.destroy)
    with patch.object(operator,'machine',machine),patch.object(tk,'Tk',return_value=test), \
            patch('oasis92_relink.run',side_effect=recover), \
            patch.object(operator,'WORK',Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch('bt-status')
        finally:
            release.set()
            done.set()
    assert seen==list(range(8)) and claims==[1] and len(calls)==2 and owner not in calls
    assert len(set(widths))==1 and widths[0][2]==800,widths


def test_park95():
    from threading import get_ident
    test=tk.Tk()
    test.withdraw()
    done=Event()
    controls,recovered,claims,observed=[],[],[],[]
    ticket,lease=object(),object()
    thread=get_ident()
    def machine(edition,messages,*args):
        def claim():
            claims.append(1)
            messages.put(('standby',None))
        controls.append((messages,args[3],claim))
        messages.put(('standby',None))
        messages.put(('usb_session94',True))
        messages.put(('projection_active',True))
        done.wait(5)
    def restore(value,closing):
        assert value is lease and not closing.is_set()
        recovered.append(get_ident())
        return 'returned'
    def step(i):
        if not controls:
            test.after(25,step,i)
            return
        messages,panel,claim=controls[0]
        children=[c for f in test.winfo_children() for c in f.winfo_children()]
        buttons={c.cget('text'):c for c in children if isinstance(c,tk.Button)}
        test.update_idletasks()
        assert test.winfo_reqwidth()==800
        if i==0:
            messages.put(('park95',ticket))
            messages.put(('projection_active',False))
        if i==1:
            b=buttons['USB 반환']
            assert b.cget('state')=='disabled'
            b.invoke()
            assert panel.empty()
            messages.put(('usb_session94',False))
        if i==2:
            b=buttons['USB 반환']
            assert b.cget('state')=='normal'
            b.invoke()
            b.invoke()
            buttons['USB 재연결'].invoke()
            assert panel.get_nowait()==('park95',ticket) and panel.empty()
            assert not recovered
            messages.put(('parked95',lease))
            messages.put(('standby',claim))
            messages.put(('park95',None))
            messages.put(('park95_done','USB 반환 확인'))
        if i==3:
            assert '연결 대기' in test.title()
            assert not recovered and not claims
            buttons['USB 복구'].invoke()
            buttons['폰 연결'].invoke()
        if i==4:
            assert len(recovered)==1 and thread not in recovered and not claims
            buttons['폰 연결'].invoke()
        observed.append(i)
        if i==5:
            assert claims==[1] and 'USB 재연결' in buttons
            assert not buttons['USB 복구'].winfo_manager()
            test.after_cancel(watchdog)
            done.set()
        else:
            test.after(150,step,i+1)
    test.after(250,step,0)
    watchdog=test.after(4000,test.destroy)
    with patch.object(operator,'machine',machine),patch.object(tk,'Tk',return_value=test), \
            patch('oasis92_relink._restore',side_effect=restore), \
            patch.object(operator,'WORK',Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch('bt-status')
        finally:
            done.set()
    assert observed==list(range(6))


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
    from oasis92_levels import Panel, Protected, hint, signals, timeline
    test=tk.Tk()
    test.withdraw()
    probe=Panel(test,None)
    samples=[(1,0,1)]*20
    probe.show('test','',signals(samples),timeline(samples))
    assert probe.trace==(5,)*20 and len(probe.strips)==3
    assert [len(bar.find_all()) for bar,_ in probe.strips]==[20]*3
    assert probe.details[2].cget('text')=='입력과 동시 20회   출력만 0회'
    assert [lane.cget('text') for lane in probe.lanes]==[
        '신호 감지    20 / 20','신호 없음    0 / 20','신호 감지    20 / 20']
    mixed=[(1,1,1)]*16+[(0,1,0)]*2+[(0,0,1)]*2
    counts=signals(mixed)
    probe.show('mixed',hint(counts),counts,timeline(mixed))
    assert probe.trace==(7,)*16+(2,2,4,4)
    assert probe.details[1].cget('text')=='출력과 동시 16회   수신만 2회'
    assert probe.details[2].cget('text')=='입력과 동시 16회   출력만 2회'
    assert probe.note.cget('text').startswith('가상 CE 신호')
    for error,expected in ((Protected(),'음량 확인'),(ValueError('device changed'),'경로 확인 필요')):
        probe.show('paired','',signals(samples),timeline(samples))
        probe.observer=Mock()
        probe.observer.poll.side_effect=error
        test.after_cancel(probe.task)
        probe.tick()
        assert probe.subtitle.cget('text')==expected
        assert not probe.trace and all(l.cget('text')=='—' for l in probe.details+probe.lanes)
    probe.button.invoke()
    assert probe.task is None and not probe.active and probe.observer is None
    assert all(l.cget('text')=='—' for l in probe.lanes)
    assert not probe.trace and all(l.cget('text')=='—' for l in probe.details)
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
    start.assert_called_once_with(operator.os.getpid(),plan='external')
    child.stdin.close.assert_called_once_with()


def test_media(edition):
    from gd13my_usb_pc import VERSION_CABLE
    test=tk.Tk()
    test.withdraw()
    done=Event()
    channel=[]
    sent=[]
    seen=[]
    lab=edition=='reference'

    def machine(name,messages,pointer,menu,closing,panel,*unused):
        channel.append((messages,panel,menu))
        if not lab:
            messages.put(('fault','AA 시작 중 USB 응답 지연'))
            messages.put(('usb',VERSION_CABLE))
            messages.put(('fault','AA 버전 응답 지연'))
        messages.put(('frame',(b'P6\n800 480\n255\n'+bytes(1152000),0)))
        done.wait(5)

    def exercise(index):
        if not channel:
            test.after(40,exercise,index)
            return
        messages,panel,menu=channel[0]
        children=[c for f in test.winfo_children() for c in f.winfo_children()]
        labels=[c.cget('text') for c in children if isinstance(c,tk.Label)]
        buttons={c.cget('text'):c for c in children if isinstance(c,tk.Button)}
        if index==0:
            assert '미디어' not in buttons
            if edition=='bt-status':
                assert '내비 메뉴' in buttons and not menu.is_set()
                messages.put(('map_return93',True))
            if not lab:
                assert operator.CABLE_STATUS in labels and operator.CABLE_ACTION in labels
                assert not any('응답 지연' in line for line in labels)
                assert '가상 iPod' not in buttons
                messages.put(('usb','기기 분리 · USB 재열거 대기'))
            buttons['가상 iPod' if lab else '현재 미디어'].invoke()
        elif index==1 and not lab:
            assert operator.CABLE_STATUS not in labels and operator.CABLE_ACTION not in labels
            assert '기기 분리 · USB 재열거 대기' in labels
            buttons['후방 진입'].invoke()
            for name in ('현재 미디어','FM1','FM2','AM','이전 방송','다음 방송','DMB'):
                buttons[name].invoke()
            if edition=='bt-status':
                assert '내비 메뉴' not in buttons
                buttons['AA 복귀 (F2)'].invoke()
                assert not menu.is_set()
            assert buttons['후방 진입'].cget('text')=='후진 해제'
            buttons['후방 진입'].invoke()
            if edition=='bt-status':
                buttons['AA 복귀 (F2)'].invoke()
                assert menu.is_set()
                menu.clear()
                messages.put(('map_return93',False))
        elif index==2 and edition=='bt-status':
            assert '내비 메뉴' in buttons and not menu.is_set()
        while not panel.empty():
            sent.append(panel.get_nowait())
        test.update_idletasks()
        seen.append(test.winfo_reqwidth())
        if index<2:
            test.after(115,exercise,index+1)
        else:
            test.after_cancel(watchdog)
            done.set()

    test.after(275,exercise,0)
    watchdog=test.after(4000,test.destroy)
    with patch.object(operator,'machine',machine), patch.object(tk,'Tk',return_value=test), \
            patch.object(operator,'WORK',Path(__file__).resolve().parents[2]/'Workspace/astra92/ui'):
        try:
            operator.launch(edition)
        finally:
            done.set()
    assert sent==([('media',True),('media',False)] if lab else
                  ['current-av',('reverse',True),('reverse',False)]), sent
    assert seen==[800]*3,seen


def test_queue95(scan=False,navi=False,media=False,prime=False,rejoin=False,combined=False,ring=False):
    import os
    launch=operator.launch
    def trial(mode):
        assert mode=='bt-status' and operator.present_trial(mode) and operator.ready_trial(mode)
        assert operator.media_trial(mode) is media
        assert operator.navi_trial(mode) is navi
        assert operator.prime_trial(mode) is prime
        assert operator.scan_trial(mode) is scan
        assert operator.rejoin_trial(mode) is rejoin
        assert operator.ring_trial(mode) is ring
        assert operator.combined_trial(mode) is combined
        launch(mode,event_loop=True)
    with patch.dict(os.environ,OASIS_PC52_SCAN='rejoin95' if rejoin else 'worker95' if scan else '',OASIS_PC52_GUIDE='ring95' if ring else 'combined95' if combined else 'prime95' if prime else 'navi95' if navi else 'ready95',
                    OASIS_PC52_PRESENT='event',OASIS_PC52_REAR='media95' if media else ''), \
            patch.object(operator,'launch',trial):
        test_standby('bt-status')
        test_media('bt-status')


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
                         (test_output_button, ()),(test_standby_repair, ()),(test_park95, ()),(test_media, ('bt-uyvy',)),(test_media, ('bt-guide',)),
                         (test_standby, ('bt-guide',)),(test_standby, ('bt-status',)),
                         (test_media, ('bt-status',)),(test_media, ('reference',)),(test_queue95, ()),(test_queue95, (True,)),
                         (test_queue95, (False,True)),(test_queue95, (False,False,True)),
                         (test_queue95, (False,True,False,True)),(test_queue95, (True,True,False,True,True)),
                         (test_queue95, (False,True,False,True,False,True)),
                         (test_queue95, (False,True,False,True,False,True,True))):
            fn(*args)
            # Retire each test's own withdrawn mock root on its Tk owner too.
            gc.collect()
            assert not errors, errors
            print(fn.__name__, *args, 'passed', flush=True)
