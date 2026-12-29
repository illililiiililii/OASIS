"""Interactive Windows .061 guest. No bench input, phone, USB or writer."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from queue import Empty, SimpleQueue
import sys
from threading import Event, Thread
from time import monotonic
import traceback

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent / 'Workspace' / 'astra90' / 'operator'
EDITIONS = {'enhanced': '개선형 · PC50', 'basic': '기본형 · PC'}


def viewport(w, h):
    unit = max(1, min(w // 5, h // 3))
    return (w - 5 * unit) // 2, (h - 3 * unit) // 2, 5 * unit, 3 * unit


def touch(rect, x, y, held):
    left, top, w, h = rect
    x, y = x - left, y - top
    if not held and not (0 <= x < w and 0 <= y < h):
        return None
    return max(0, min(799, (800 * x + 400) // w)), max(0, min(479, (480 * y + 240) // h))


def machine(edition, messages, pointer, menu, closing, panel, directory):
    from check89_live import (chain, lab, PINS, ROM, v, mount, read_files, read_sectors,
                              PREF, config, fm_powerup)
    from gd13my_disk_state import persistent_diska
    from oasis89_cp import address_registers, scalar_registers, scalar_writes
    import view_gd13my as viewer

    if not __debug__ or edition not in EDITIONS or lab.disk_usage(lab.WORK).free < 10 << 30:
        raise ValueError('PC 환경 또는 저장 공간을 확인하세요.')
    assert all(lab.file_hash(p) == PINS[p] for p in (ROM, lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL'] = str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND = 4500000
    v.verify_stock(v.NAVIGATION, lab.NAV.read_bytes())
    journals, app = chain('enhanced' if edition == 'enhanced' else 'factory89')

    class Manual(viewer.WindowedRun):
        prompt = False

        def flush_serial(self):
            self.uart.drain_diagnostics()
            if not self.prompt and viewer.navigation_consent_point(self.display, self.uart.output):
                self.prompt = True
                self.messages.put(('consent', None))
                print('consent ready', self.clock_ticks(), flush=True)

    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK, lab.MEDIA, journals))
        image = v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                      stack.enter_context(lab.STOCK.open('rb')))
        parts, sectors = read_sectors(image, journals)
        with mount(image, parts, sectors, 0) as fs:
            assert read_files(fs) == app
        if edition == 'enhanced':
            from check89_renderer import install
            install(image, parts, sectors, app, profile=50)
        assert sha256(config(image, parts, sectors)).hexdigest() == PREF
        image.seek(0)
        lo = lab.DISK_START_LBA
        card = v.ReadOnlyHsMmc(image, first_lba=lo,
                               writable_lbas=(lo, lo + lab.MEDIA.stat().st_size // 512))
        card.initial_sectors.update(sectors)
        # Bind the database to the actual seed as well as the backing partition hashes.
        identity = sha256()
        for sector, data in sorted(sectors.items()):
            identity.update(sector.to_bytes(8, 'little'))
            identity.update(data)
        saved = stack.enter_context(persistent_diska(directory / (identity.hexdigest() + '.db'), card))
        print('seed ready', edition, len(sectors), saved, flush=True)
        guest = Manual(ROM.read_bytes(), card, messages, pointer, menu, closing, directory / 'display',
                       controls=panel, display_mode=2, virtual_camera=True, virtual_bluetooth=True,
                       virtual_radio=True, virtual_dmb=True, dmb_connected=False)
        fm_powerup(guest.micom)
        guest.stock_renderer = v.GuestGL(guest, lab.NAV)
        stack.callback(guest.stock_renderer.close)
        for accessor in (address_registers, scalar_registers, scalar_writes):
            stack.enter_context(accessor(guest.cpu))
        report = guest.run_window(365 * 86400)
        if report['stop'] != 'guest_stopped' or not closing.is_set():
            raise RuntimeError(report['stop'])
    print('user power off, committed', flush=True)


def launch(edition):
    import tkinter as tk
    from tkinter import messagebox
    from PIL import Image, ImageTk
    from view_gd13my import ViewerMessages

    folder = WORK / edition
    if folder.resolve() != folder:
        raise ValueError('operator folder must not be redirected')
    folder.mkdir(exist_ok=True, parents=True)
    root = tk.Tk()
    root.title('OASIS 90   ·   직접 조작   |   ' + EDITIONS[edition] + '   |   GD13MY .061')
    root.configure(bg='#0e1928')
    root.minsize(675, 456)
    root.option_add('*Font', '{Malgun Gothic} 10')
    bar = tk.Frame(root, bg='#13253a', padx=8, pady=7)
    bar.pack(side='bottom', fill='x')
    buttons = tk.Frame(root, bg='#13253a', padx=6, pady=4)
    buttons.pack(side='bottom', fill='x')
    canvas = tk.Canvas(root, width=800, height=480, bg='#060c13', highlightthickness=0)
    canvas.pack(fill='both', expand=True)
    screen = canvas.create_image(0, 0, anchor='nw')
    standby = canvas.create_text(400, 240, text='순정 WinCE 부팅 중', fill='#c6ddf8',
                                 font=('Malgun Gothic', 15, 'bold'))
    note = tk.StringVar(value='디스크 확인 중  ·  동의 화면에서 직접 눌러 주세요')
    timing = tk.StringVar()
    for var, side in ((note, 'left'), (timing, 'right')):
        tk.Label(bar, textvariable=var, bg='#13253a', fg='#bcdbfd').pack(side=side)
    messages, pointer, panel = ViewerMessages(), SimpleQueue(), SimpleQueue()
    menu, closing = Event(), Event()
    rect, frame, picture, held = viewport(800, 480), None, None, None
    start, latest, last = monotonic(), 0, 0

    def draw(event=None):
        nonlocal rect, picture
        rect = viewport(canvas.winfo_width(), canvas.winfo_height())
        x, y, w, h = rect
        canvas.coords(standby, x+w//2, y+h//2)
        if frame is not None:
            canvas.itemconfigure(standby, state='hidden')
            scaled = frame if frame.size == (w, h) else frame.resize((w, h), Image.Resampling.BILINEAR)
            picture = ImageTk.PhotoImage(scaled)
            canvas.coords(screen, x, y)
            canvas.itemconfigure(screen, image=picture)

    def contact(event, phase):
        nonlocal held
        if frame is None or closing.is_set() or (held is None) != (phase == 'press'):
            return
        pos = touch(rect, event.x, event.y, held is not None)
        if pos is None or (phase == 'move' and pos == held):
            return
        for _ in range(12 if phase == 'press' else 1):
            pointer.put((*pos, phase != 'release'))
        held = None if phase == 'release' else pos

    def release(_):
        nonlocal held
        if held is not None:
            pointer.put((*held, False))
            held = None

    canvas.bind('<Configure>', draw)
    for event, phase in (('<Button-1>', 'press'), ('<B1-Motion>', 'move'), ('<ButtonRelease-1>', 'release')):
        canvas.bind(event, lambda e, p=phase: contact(e, p))
    root.bind('<FocusOut>', release)
    reverse, dmb = tk.BooleanVar(), tk.BooleanVar()

    def send(key):
        if frame is None or closing.is_set():
            return
        if key == 'menu':
            menu.set()
        elif key in ('media', 'dmb', 'phone'):
            panel.put((key, True))
            panel.put((key, False))
        elif key == 'reverse':
            reverse.set(not reverse.get())
            panel.put(('reverse', reverse.get()))
            gear.configure(text='후진 해제' if reverse.get() else '후방 진입',
                           bg='#91442d' if reverse.get() else '#205c94')
        else:
            panel.put(key)
        note.set('MICOM 입력 접수  ·  순정 화면 전환 대기')

    rows = [[('내비 메뉴', 'menu'), ('현위치', 'position'), ('목적지', 'destination'),
             ('CLOCK', 'clock_short'), ('시계 길게', 'clock_held'), ('음량 −', 'volume_down'),
             ('음량 +', 'volume_up'), ('후방 진입', 'reverse')],
            [('FM1', ('radio-band', 129)), ('FM2', ('radio-band', 130)), ('AM', ('radio-band', 113)),
             ('이전 방송', ('radio-seek', -1)), ('다음 방송', ('radio-seek', 1)),
             ('DMB', 'dmb'), ('미디어', 'media'), ('전화', 'phone')]]
    for row, keys in enumerate(rows):
        for col, (caption, key) in enumerate(keys):
            buttons.columnconfigure(col, weight=1, uniform='key')
            button = tk.Button(buttons, text=caption, command=lambda k=key: send(k),
                               bg='#233f5d', fg='white', relief='flat', activebackground='#467db2',
                               activeforeground='white', pady=4, bd=0)
            button.grid(row=row, column=col, padx=2, pady=2, sticky='ew')
            if key == 'reverse':
                gear = button
                gear.configure(bg='#205c94')
    tk.Checkbutton(bar, text='DMB 신호', variable=dmb, fg='#d3e8ff', bg='#13253a',
                   selectcolor='#205c94', activebackground='#233f5d', activeforeground='white',
                   command=lambda: panel.put(('dmb-input', dmb.get()))).pack(side='right', padx=12)
    for key, name in zip((2, 3, 4, 7, 8, 9, 10), ('menu', 'position', 'destination', 'volume_down',
                                                  'volume_up', 'clock_short', 'clock_held')):
        root.bind(f'<F{key}>', lambda _, n=name: send(n))

    def worker():
        try:
            machine(edition, messages, pointer, menu, closing, panel, folder)
        except Exception as exc:
            traceback.print_exc()
            messages.put(('failed', str(exc) or type(exc).__name__))
        else:
            messages.put(('finished', None))

    def poll():
        nonlocal frame, latest, last
        try:
            while True:
                kind, data = messages.get_nowait()
                if kind == 'frame':
                    frame = Image.open(BytesIO(data[0])).convert('RGB')
                    draw()
                elif kind == 'heartbeat':
                    guest, contacts = data
                    now = monotonic()
                    timing.set(f'CE {guest:,}초  ·  터치 표본 {contacts:,}')
                    if now - last > 20:
                        print('heartbeat', round(now-start), guest, contacts, flush=True)
                        last = now
                    if not latest:
                        note.set('순정 부팅 중  ·  동의 버튼 활성화 대기')
                    latest = guest + 1
                elif kind == 'consent':
                    note.set('동의 버튼 활성화  ·  화면에서 직접 눌러 주세요')
                elif kind == 'navigation_ready':
                    note.set('내비 준비 완료  ·  홈과 지도는 화면에서 전환하세요')
                    print('navigation ready', flush=True)
                elif kind == 'menu':
                    note.set(data)
                elif kind == 'failed':
                    messagebox.showerror('OASIS 90', '가상 CE 실행 또는 저장 오류\n' + data)
                    root.destroy()
                    return
                elif kind == 'finished':
                    root.destroy()
                    return
        except Empty:
            root.after(35, poll)

    def close():
        closing.set()
        note.set('종료와 상태 저장 중')

    root.protocol('WM_DELETE_WINDOW', close)
    Thread(target=worker, daemon=False).start()
    root.after(35, poll)
    root.mainloop()


if __name__ == '__main__':
    launch(sys.argv[1] if len(sys.argv) == 2 else 'enhanced')
