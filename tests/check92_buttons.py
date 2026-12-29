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


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    test_button()
    test_button('bt-fast')
