"""Manual .061 desktop. Only the volatile live mode may attach the enrolled phone."""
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

from oasis90_fast import metric

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent / 'Workspace' / 'astra90' / 'operator'
R14_TEST = 'r14-installed'
R17_TEST = 'r17-installed'
R17P_TEST = 'r17p-installed'
INSTALLED = frozenset((R14_TEST,R17_TEST,R17P_TEST))
EDITIONS = {
    R17P_TEST: 'A011-R17P · 개선형 설치본 · CE SW',
    R17_TEST: 'A011-R17 · 개선형 설치본 · CE SW',
    R14_TEST: 'A011-R14 · 개선형 설치본 · CE SW',
    'bt-pcm': '실폰 AA · BT 음악 · USB 안내  |  PC50',
    'bt-status': '실폰 AA · BT 음악 · USB 안내  |  PC52 · 시스템 상태',
    'bt-guide': '실폰 AA · BT 음악 · USB 안내  |  PC50 · 안내음 시험',
    'bt-rows': '실폰 AA · BT 음악 · USB 안내  |  PC50 · 화면 복사 시험',
    'bt-uyvy': '실폰 AA · BT 음악 · USB 안내  |  PC50 · PC 색상 변환',
    'bt-ready': '실폰 AA · BT 음악 · USB 안내  |  PC50 · 준비 실행',
    'bt-fast': '실폰 AA · BT 음악 · USB 안내  |  PC50 · PC 복호 시험',
    'bt-idle': '실폰 AA · BT · 유휴 연결 시험  |  PC50',
    'bt': '고속 · 실폰 AA · 순정 BT  |  PC50',
    'live': '고속 · 실폰 AA  |  PC50',
    'enhanced': '고속 · 개선형 · PC50',
    'basic': '고속 · 기본형 · PC',
    'reference': '개선형 · Python 화면 대조 · PC50',
}
PACKED = frozenset(('bt-uyvy', 'bt-rows', 'bt-guide', 'bt-status'))
PLANAR = PACKED | {'bt-ready', 'bt-fast'}
EXTERNAL = PLANAR | {'bt-pcm'}
# Installed APPs use the same guarded phone owner. No PC52 codec or provisioner.
WAITING = PACKED | {'bt-ready'} | INSTALLED
PHONE = EXTERNAL | frozenset(('live', 'bt', 'bt-idle')) | INSTALLED


CABLE_STATUS = 'AA 버전 응답 없음  ·  USB 케이블 재연결 필요'
CABLE_ACTION = '같은 USB 포트에 케이블을 뺐다가 다시 연결하세요'

REPAIR_NOTES = {
    'checking': 'BT 소리 확인 중  ·  첫 음악 출력 점검',
    'cancelled': 'BT 소리 확인 취소  ·  재생과 연결 상태 확인',
    'signal': 'BT 출력 신호 확인  ·  재시작 없이 유지',
    'recovered': 'BT 소리 복구 후 출력 신호 확인',
    'quiet': 'BT 출력 신호 없음  ·  폰에서 재생과 출력 기기를 확인하세요',
    'protected': '기존 음소거와 음량 유지  ·  Windows 믹서를 확인하세요',
    'unmatched': 'BT 출력 세션 확인 불가  ·  기기와 Windows 출력을 확인하세요',
    'changed': '출력 장치 또는 세션 변경  ·  재생 상태를 확인하세요',
    'restore-error': 'BT 음소거 복원 확인 실패  ·  Windows 믹서를 확인하세요',
    'unavailable': 'BT 소리 확인 실패  ·  수신기와 측정 도구를 확인하세요',
}


SIGNAL_MS = 8000
BT_OPEN_NOTES = {
    'timeout': 'BT 연결 시간 초과  ·  휴대폰의 Bluetooth를 확인하고 다시 연결하세요.',
    'denied': 'Windows에서 BT 연결을 거부했습니다. Bluetooth 설정을 확인하세요.',
    'failed': 'BT 연결에 실패했습니다. 휴대폰과 PC의 페어링 상태를 확인하세요.',
}
BT_LOST = 'BT 수신이 끊겼습니다. 오른쪽 BT 재연결을 누르세요.'
BT_ENDED = 'BT 수신기가 종료됐습니다. Windows 연결 상태를 확인하세요.'
BT_READY = 'BT 수신 연결됨  ·  음향 경로를 눌러 출력 신호를 확인하세요.'
BT_REQUESTED = 'BT 재연결 요청 완료  ·  연결 표시와 음악 확인'


def route_caption(edition, selected, opened, result=None):
    """Receiver state is independent of measured output and of the USB prompt route."""
    if edition not in EXTERNAL or 'BT' not in selected:
        return selected
    state = {True:'BT 연결됨', False:'BT 미연결', None:'BT 확인 중'}[opened]
    if opened:
        state = {'signal':'BT 신호 확인', 'recovered':'BT 소리 복구',
                 'checking':'BT 신호 검사', 'quiet':'BT 신호 없음',
                 'protected':'BT 음량 확인', 'restore-error':'BT 복원 오류',
                 'unmatched':'BT 확인 불가', 'unavailable':'BT 확인 불가',
                 'changed':'BT 장치 변경'}.get(result,state)
    return state + (' · USB 안내' if '안내' in selected else '')


def viewport(w, h):
    unit = max(1, min(w // 5, h // 3))
    return (w - 5 * unit) // 2, (h - 3 * unit) // 2, 5 * unit, 3 * unit


def upload_picture(master, previous, image):
    """Reuse Tk storage only while the canvas pixel dimensions are unchanged."""
    from PIL import ImageTk
    if previous is not None and (previous.width(), previous.height()) == image.size:
        previous.paste(image)
        return previous
    return ImageTk.PhotoImage(image, master=master)


def touch(rect, x, y, held):
    left, top, w, h = rect
    x, y = x - left, y - top
    if not held and not (0 <= x < w and 0 <= y < h):
        return None
    return max(0, min(799, (800 * x + 400) // w)), max(0, min(479, (480 * y + 240) // h))


def returned_trial(edition):
    return (edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE') in ('returned96','media96')
            and os.environ.get('OASIS_PC52_PRESENT')=='event'
            and not any(os.environ.get('OASIS_PC52_'+k) for k in ('SCAN','REAR','PLANES')))


def ahead_trial(edition):
    return returned_trial(edition) or (edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='ahead96'
            and os.environ.get('OASIS_PC52_PRESENT')=='event'
            and not os.environ.get('OASIS_PC52_SCAN') and not os.environ.get('OASIS_PC52_REAR'))


def planes_trial(edition):
    if not os.environ.get('OASIS_PC52_PLANES'):
        return False
    if os.environ['OASIS_PC52_PLANES'] not in ('mf96','pack96') or not ahead_trial(edition):
        raise ValueError('전용 PC52 복호 시험 설정을 확인하세요.')
    return True


def desktop_video(guest,fixture,packed,planes,device,*,pack=False):
    if (pack and not planes) or (planes and not packed):
        raise ValueError('PC52 UYVY 출력이 필요합니다.')
    return device(guest,fixture,desktop=True,color=packed,packed=packed,
                  direct_desktop=packed,plane_trial=planes,pack_trial=pack,group_trial=pack)


def ring_trial(edition):
    return ahead_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='ring95'


def combined_trial(edition):
    return ring_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='combined95'


def prime_trial(edition):
    return combined_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='prime95'


def navi_trial(edition):
    return prime_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='navi95'


def ready_trial(edition):
    return navi_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='ready95'


def rejoin_trial(edition):
    return (prime_trial(edition) and os.environ.get('OASIS_PC52_SCAN')=='rejoin95'
            and os.environ.get('OASIS_PC52_PRESENT')=='event')


def scan_trial(edition):
    return rejoin_trial(edition) or (ready_trial(edition) and os.environ.get('OASIS_PC52_SCAN')=='worker95'
            and os.environ.get('OASIS_PC52_PRESENT')=='event')


def retry_trial(edition):
    return ready_trial(edition) or edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='retry94'


def pressure_trial(edition):
    return retry_trial(edition) or (edition=='bt-status' and os.environ.get('OASIS_PC52_GUIDE')=='pressure94')


def rear_trial(edition):
    return edition=='bt-status' and os.environ.get('OASIS_PC52_REAR')=='674'


def media_trial(edition):
    if os.environ.get('OASIS_PC52_GUIDE')=='media96':
        return returned_trial(edition)
    return (edition=='bt-status' and os.environ.get('OASIS_PC52_REAR')=='media95'
            and os.environ.get('OASIS_PC52_GUIDE')=='ready95'
            and os.environ.get('OASIS_PC52_PRESENT')=='event' and not scan_trial(edition))


def prepare_rear(image,parts,sectors,app,phone,*,media=False):
    """Only the two pinned PC52 resource layouts, in volatile PC RAM."""
    from check89_layout import TARGET,hot,MEDIA95
    from check89_live import v
    from oasis89_hot import SOURCE89,REORDERED89
    from oasis92_standby import Standby
    if (not __debug__ or not isinstance(image,v.AppPartitionOverlay) or type(sectors) is not dict
            or not isinstance(phone,Standby) or phone.phone is not None or phone.controller.connected
            or phone.controller.transport is not phone or len(app)!=125 or app[TARGET].hex()!=SOURCE89):
        raise ValueError('PC52 후방 시험용 대기 환경을 확인하세요.')
    # A pending click is only an Event. Its owner does not poll until boot.
    before=monotonic()
    mode,count,pin=('media95',149463,MEDIA95) if media else ('hot',115646,REORDERED89)
    updated,proof,files=hot(image,parts,sectors,app,mode=mode)
    if (proof!=dict(mode=mode,sectors=count,source=SOURCE89,result=pin,untouched=124)
            or files!=app|{TARGET:bytes.fromhex(pin)}):
        raise ValueError('후방 리소스 대조 실패')
    if not media:
        metric('rear94',proof['sectors'],round(monotonic()-before,3))
    return updated,files


def settings_profile(edition):
    controls=os.environ.get('OASIS_SETTINGS_UI','')
    if not controls:
        return 52 if edition=='bt-status' else 50
    if (controls!='controls' or edition not in ('enhanced','bt-status') or
            any(os.environ.get('OASIS_PC52_'+k) for k in ('REAR','PLANES','SCAN','GUIDE','PRESENT'))):
        raise ValueError('전용 설정 화면과 별도 시험 옵션은 함께 사용할 수 없습니다.')
    return 63


def machine(edition, messages, pointer, menu, closing, panel, directory, idle=None):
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
    profile=settings_profile(edition)
    live = edition in PHONE
    menu_install = edition in INSTALLED
    counter_mode=os.environ.get('OASIS95_FIELD_COUNTERS','')
    if counter_mode and (counter_mode!='virtual' or edition!=R17_TEST):
        raise ValueError('R17 virtual field counters only')
    if menu_install:
        if edition==R17P_TEST:
            from check_oasis96_stage import checked_app
        elif edition==R17_TEST:
            from oasis95_installed import checked_app
        else:
            from oasis_r14_phone import checked_app
        journals, app = checked_app()
    else:
        journals, app = chain('enhanced' if edition != 'basic' else 'factory89')

    class Manual(viewer.WindowedRun):
        prompt = False

        def flush_serial(self):
            self.uart.drain_diagnostics()
            point = None if self.prompt else viewer.navigation_consent_point(self.display, self.uart.output)
            if point:
                self.prompt = True
                self.messages.put(('consent', point if edition==R17P_TEST else None))
                metric('consent ready', self.clock_ticks())

    with ExitStack() as stack:
        phone = None
        fixture = None
        packed = edition in PACKED
        if os.environ.get('OASIS_PC52_GUIDE') in ('returned96','media96') and not returned_trial(edition):
            raise ValueError('독립 PC52 안내음 시험 설정을 확인하세요.')
        planes = planes_trial(edition)
        pack = planes and os.environ['OASIS_PC52_PLANES']=='pack96'
        if pack:
            from pack96_pc import load as checked_pack
            checked_pack()
        if planes:
            # Resolve the system export before the first phone request.
            from planes96 import system_copy
            system_copy()
        if edition in PLANAR:
            from build92_host import build
            from host92_video import install as install_fixture, VideoDevice
            fixture = build(color=packed,packed=packed)
        machine_class = Manual
        if live:
            from oasis90_fast import Live, connect, enroll, setup

            class PhoneGuest(Live, Manual):
                session94 = False

            machine_class = PhoneGuest
            if menu_install:
                from oasis_r14_phone import InstalledProbe
                class InstalledGuest(InstalledProbe, PhoneGuest):
                    observe_stop95 = edition in (R17_TEST,R17P_TEST)
                    if counter_mode:
                        from oasis95_counters import Counters
                        field95=Counters()

                        def service_usb_test(self):
                            super().service_usb_test()
                            for row in self.field95.read(self.uart.output):
                                metric('R17 field', round(monotonic()-self.boot_started,4), *row)
                machine_class = InstalledGuest
            if edition in WAITING:
                from oasis92_standby import Standby
                phone = Standby(stack, messages, closing)
                phone.parallel_inventory = scan_trial(edition)
                if menu_install:
                    phone.start_bt = False
                phone.rejoin_inventory = rejoin_trial(edition)
                if idle is not None:
                    stack.enter_context(idle.activity)
                    class StandbyGuest(machine_class):
                        def poll_devices(self, cpu):
                            super().poll_devices(cpu)
                            idle.after_poll(self)
                    machine_class = StandbyGuest
            else:
                phone = connect(stack, messages)
                if edition in EXTERNAL:
                    from oasis90_fast import receive_bt91
                    receive_bt91(messages, guarded=edition in PLANAR)
        stack.enter_context(lab.hold(lab.STOCK, lab.MEDIA, journals))
        image = v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                      stack.enter_context(lab.STOCK.open('rb')))
        parts, sectors = read_sectors(image, journals)
        with mount(image, parts, sectors, 0) as fs:
            assert read_files(fs) == app
        if rear_trial(edition) and pressure_trial(edition):
            raise ValueError('후방과 USB 안내 시험은 별도로 실행하세요.')
        if media_trial(edition):
            started=monotonic()
            sectors,app=prepare_rear(image,parts,sectors,app,phone,media=True)
            media_time=round(monotonic()-started,3)
        elif rear_trial(edition):
            sectors,app=prepare_rear(image,parts,sectors,app,phone)
        if not menu_install and edition != 'basic':
            from check89_renderer import install
            install(image, parts, sectors, app, profile=profile)
        assert sha256(config(image, parts, sectors)).hexdigest() == PREF
        if menu_install:
            assert fixture is None and live and not packed
            if edition==R17P_TEST:
                metric('R17P verified APP',len(app),'CE SW, stock loader, package only')
            elif edition==R17_TEST:
                metric('R17 verified APP',len(app),'CE SW, stock loader')
            else:
                metric('R14 verified APP',len(app),'CE SW, no PC enrollment')
        elif live:
            enroll(image, parts, sectors, usb_audio=edition == 'live', idle=edition == 'bt-idle',
                   external=edition in EXTERNAL, why=edition in WAITING, packed=packed,
                   prompt=edition in ('bt-guide','bt-status'), carry=edition=='bt-status',
                   pressure=pressure_trial(edition),retry=retry_trial(edition),ready=ready_trial(edition),
                   navi=navi_trial(edition),prime=prime_trial(edition),combined=combined_trial(edition),ring=ring_trial(edition),
                   ahead=ahead_trial(edition),returned=returned_trial(edition))
            if fixture is not None:
                install_fixture(fixture,image,parts,sectors,color=packed,packed=packed)
                if edition=='bt-rows':
                    from build92_rows import install as install_rows
                    assert phone.phone is None and packed and not phone.request.is_set()
                    install_rows(image,parts,sectors)
                assert sha256(config(image,parts,sectors)).hexdigest() == PREF
        image.seek(0)
        lo = lab.DISK_START_LBA
        card = v.ReadOnlyHsMmc(image, first_lba=lo,
                               writable_lbas=(lo, lo + lab.MEDIA.stat().st_size // 512))
        if counter_mode:
            from oasis95_counters import opt_in
            sectors=opt_in(mount,image,parts,sectors)
            metric('R17 virtual field counters enabled')
        card.initial_sectors.update(sectors)
        # Bind the database to the actual seed as well as the backing partition hashes.
        saved = 0
        if not live:
            identity = sha256()
            for sector, data in sorted(sectors.items()):
                identity.update(sector.to_bytes(8, 'little'))
                identity.update(data)
            saved = stack.enter_context(persistent_diska(directory / (identity.hexdigest() + '.db'), card))
        metric('seed ready', edition, len(sectors), saved)
        if pressure_trial(edition):
            metric('prompt94', 'returned' if returned_trial(edition) else 'ahead' if ahead_trial(edition) else 'ring' if ring_trial(edition) else 'combined' if combined_trial(edition) else 'prime' if prime_trial(edition) else 'navi' if navi_trial(edition) else 'ready' if ready_trial(edition) else 'retry' if retry_trial(edition) else 'pressure')
        if media_trial(edition):
            metric('media95',149463,media_time)
        if edition in WAITING:
            from oasis92_cores import companion
            phone.restore_cores = companion(stack, WORK/'phone.lock', metric)
        guest = machine_class(ROM.read_bytes(), card, messages, pointer, menu, closing, directory / 'display',
                       controls=panel, display_mode=2, phone_port=phone,
                       usb_clock_units=64000000 if live else None, virtual_camera=True, virtual_bluetooth=True,
                       virtual_radio=True, virtual_dmb=True, dmb_connected=False)
        guest.operator_media=edition!='reference'
        if menu_install:
            guest.park95_enabled=True
        if edition=='bt-status':
            from oasis90_fast import MapReturn93
            guest.map_return93=MapReturn93(messages)
            guest.observe_wave95=ring_trial(edition)
            guest.park95_enabled=not phone.parallel_inventory or phone.rejoin_inventory
        fm_powerup(guest.micom)
        guest.stock_renderer = v.GuestGL(guest, lab.NAV, backend=None if edition == 'reference' else 'auto')
        stack.callback(guest.stock_renderer.close)
        if live:
            service = None
            if fixture is not None:
                from oasis92_fault import fault_registers
                stack.enter_context(fault_registers(guest))
                service = desktop_video(guest,fixture,packed,planes,VideoDevice,pack=pack)
                if planes:
                    metric('planes96','MF-I420-SSE2-group' if pack else 'MF-I420')
                stack.callback(service.dispose)
                guest.video92 = service
            setup(stack, guest, messages, v.GUEST_TICKS_PER_SECOND, service=service)
        elif edition != 'reference':
            from oasis90_fast import fast_lcd
            fast_lcd(guest)
        for accessor in (address_registers, scalar_registers, scalar_writes):
            stack.enter_context(accessor(guest.cpu))
        report = guest.run_window(365 * 86400)
        if report['stop'] != 'guest_stopped' or not closing.is_set():
            raise RuntimeError(report['stop'])
    metric('user power off', 'volatile' if live else 'committed')


def present_trial(edition):
    return (pressure_trial(edition) and not rear_trial(edition)
            and os.environ.get('OASIS_PC52_PRESENT')=='event')


def launch(edition, *, event_loop=False, installed_test=None):
    from oasis95_installed import select
    edition=select(edition,os.environ.get('OASIS95_INSTALLED'))
    if installed_test is not None and edition!=R17P_TEST:
        raise ValueError('single R17P install test only')
    import tkinter as tk
    from tkinter import messagebox
    from PIL import Image, ImageTk
    from view_gd13my import ViewerMessages

    live = edition in PHONE
    buttons=settings_profile(edition)==63
    folder = WORK / (edition+'-controls' if buttons else edition)
    if folder.resolve() != folder:
        raise ValueError('operator folder must not be redirected')
    folder.mkdir(exist_ok=True, parents=True)
    root = tk.Tk()
    title = 'OASIS 90   ·   직접 조작   |   ' + EDITIONS[edition] + '   |   GD13MY .061'
    waiting = edition in WAITING
    idle = None
    if waiting:
        from oasis92_standby import IdleWait
        from emulate_gd13my import TIMER_HZ
        idle = IdleWait(TIMER_HZ)
        for gesture in ('<ButtonPress>', '<ButtonRelease>', '<B1-Motion>', '<KeyPress>', '<FocusIn>'):
            root.bind_all(gesture, lambda e: idle.activity.set(), add='+')
    claim = None
    recovering = usb_busy = claiming = False
    return_ticket = parked_owner = None
    recovery_note = ''
    standby_title = 'OASIS 90   ·   직접 조작   |   PC50 · 폰 연결 대기'
    if edition=='bt-status':
        standby_title = 'OASIS 90   ·   직접 조작   |   PC52 · 폰 연결 대기 · 시스템 상태'
    elif edition in PACKED:
        standby_title += {'bt-guide':' · 안내음 시험', 'bt-rows':' · 화면 복사 시험'}.get(edition,' · PC 색상 변환')
    if ready_trial(edition):
        standby_title += ' · USB 안내 대기열'
        title += ' · USB 안내 대기열'
        if navi_trial(edition):
            standby_title += ' · 안내 포커스'
            title += ' · 안내 포커스'
        if prime_trial(edition):
            standby_title += ' · 안내 출력 준비'
            title += ' · 안내 출력 준비'
        if ring_trial(edition):
            standby_title += ' · 출력 버퍼 확인'
            title += ' · 출력 버퍼 확인'
        if combined_trial(edition):
            standby_title += ' · 음악과 안내'
            title += ' · 음악과 안내'
        if scan_trial(edition):
            standby_title += ' · 병렬 USB 확인'
            title += ' · 병렬 USB 확인'
    elif retry_trial(edition):
        standby_title += ' · 안내 출력 재시도'
        title += ' · 안내 출력 재시도'
    elif pressure_trial(edition):
        standby_title += ' · USB 안내 시험'
        title += ' · USB 안내 시험'
    if media_trial(edition):
        standby_title += ' · 미디어 전환'
        title += ' · 미디어 전환'
    if rear_trial(edition):
        standby_title += ' · 후방 시험'
        title += ' · 후방 시험'
    if event_loop:
        standby_title += ' · 화면 응답 시험'
        title += ' · 화면 응답 시험'
    if buttons:
        title='OASIS 91   ·   개선형 설정   |   '+('실폰 AA · BT 음악 · USB 안내' if live else 'PC · 직접 조작')
        standby_title='OASIS 91   ·   개선형 설정   |   폰 연결 대기'
    if edition in INSTALLED:
        version={R17_TEST:'R17',R17P_TEST:'R17P',R14_TEST:'R14'}[edition]
        title=f'OASIS A011-{version}  ·  개선형 설치본  |  실폰 USB 시험  ·  CE SW'
        standby_title=title+'  ·  폰 연결 대기'
    root.title(standby_title if waiting else title)
    root.configure(bg='#0e1928')
    root.minsize(675, 456)
    root.option_add('*Font', '{Malgun Gothic} 10')
    bar = tk.Frame(root, bg='#13253a', padx=8, pady=7)
    bar.pack(side='bottom', fill='x')
    buttons = tk.Frame(root, bg='#13253a', padx=6, pady=4)
    buttons.pack(side='bottom', fill='x')
    connection = tk.StringVar(value='폰 연결 대기  ·  기존 실폰 창 유지' if waiting else '삼성폰과 WinUSB 연결 확인 중')
    device = tk.StringVar(value='가상 CE 준비 중')
    map_device = '지도 준비 중'
    route = tk.StringVar(value='BT 대기' if waiting else '음악 설정  ·  ' + ('USB' if edition == 'live' else '순정 BT'))
    if edition in INSTALLED:
        route.set('R17 · 등록 환경' if os.environ.get('OASIS95_INSTALLED') else '설치본 단독')
    refresh = None
    level_panel = None

    def expire_levels():
        nonlocal level_panel
        old,level_panel=level_panel,None
        if old is not None and old.stdin is not None:
            try:
                old.stdin.close()
            except OSError:
                pass

    def open_levels():
        nonlocal level_panel
        if closing.is_set() or not receiver or 'BT' not in selected_route:
            return
        if level_panel is not None and level_panel.poll() is None:
            note.set('열려 있는 음향 경로 창에서 신호를 확인하세요.')
            return
        try:
            from oasis92_levels import start_for_desktop
            expire_levels()
            level_panel = start_for_desktop(os.getpid(),plan='external' if '안내' in selected_route else 'bt')
        except OSError:
            note.set('음향 경로 창을 열지 못했습니다. 실폰 연결은 유지됩니다.')

    def reconnect_bt(sound=False):
        nonlocal refresh
        if refresh is None or closing.is_set():
            return
        request, refresh = refresh, None
        bt_retry.configure(state='disabled')
        bt_repair.configure(state='disabled')
        display_route('checking' if sound else None)
        # Pass the displayed state as well as checking the child at receipt.
        if (request(sound=False, closed=True) if not sound and receiver is not True
                else request(sound=sound)):
            note.set('BT 소리 확인 중  ·  폰에서 음악을 재생하세요' if sound
                     else 'BT 수신기 다시 연결 중  ·  USB 유지')
        else:
            display_route('unavailable')
            note.set('BT 수신기 종료  ·  페어링과 실행 상태 확인')

    if live:
        status = tk.Frame(root, bg='#0d3458', padx=10, pady=3)
        status.pack(side='bottom', fill='x')
        if edition in EXTERNAL:
            bt_retry = tk.Button(status, text='BT 재연결', command=reconnect_bt, state='disabled',
                                 fg='white', bg='#22577a', relief='flat', padx=7, pady=0, bd=0)
            bt_retry.pack(side='right')
            bt_repair = tk.Button(status, text='소리 복구', command=lambda: reconnect_bt(True),
                                  state='disabled', fg='white', bg='#22577a', relief='flat', padx=7, pady=0, bd=0)
            bt_repair.pack(side='right', padx=(0, 4))
            audio_path = tk.Label(status, textvariable=route, state='disabled',
                                  fg='#b2efd0', disabledforeground='#b2efd0', bg='#0d3458',
                                  bd=0, padx=6, pady=1, highlightthickness=1,
                                  highlightbackground='#0d3458', highlightcolor='#c6ddf8')
            show_levels = audio_path.register(open_levels)
            for event in ('<ButtonRelease-1>', '<Return>', '<space>'):
                audio_path.bind(event, show_levels)
            audio_path.pack(side='right', padx=4)
        else:
            tk.Label(status, textvariable=route, bg='#0d3458', fg='#b2efd0', padx=6).pack(side='right')
        tk.Label(status, textvariable=device, bg='#0d3458', fg='#a5ddff').pack(side='right')
        tk.Label(status, textvariable=connection, width=1, anchor='w', bg='#0d3458', fg='#ffffff').pack(
            side='left', fill='x', expand=True)
    canvas = tk.Canvas(root, width=800, height=480, bg='#060c13', highlightthickness=0)
    canvas.pack(fill='both', expand=True)
    screen = canvas.create_image(0, 0, anchor='nw')
    standby = canvas.create_text(400, 240, text='순정 WinCE 부팅 중', fill='#c6ddf8',
                                 font=('Malgun Gothic', 15, 'bold'))
    note = tk.StringVar(value='디스크 확인 중  ·  동의 화면에서 직접 눌러 주세요')
    timing = tk.StringVar()
    tk.Label(bar, textvariable=note, bg='#13253a', fg='#bcdbfd', anchor='w', width=1).pack(
        side='left', fill='x', expand=True)
    # Reserve the counter area before the first heartbeat. Otherwise the
    # first reading moves the USB buttons under a stationary pointer.
    timing_box = tk.Frame(bar, width=211, height=22, bg='#13253a')
    timing_box.pack(side='right')
    timing_box.pack_propagate(False)
    tk.Label(timing_box, textvariable=timing, anchor='e', bg='#13253a', fg='#bcdbfd').pack(fill='both', expand=True)
    from oasis90_input import TouchQueue
    messages, pointer, panel = ViewerMessages(), TouchQueue(), SimpleQueue()
    receiver = None
    selected_route = route.get()
    projected = False
    clear_signal = None

    def cancel_signal():
        nonlocal clear_signal
        if clear_signal is not None:
            root.after_cancel(clear_signal)
            clear_signal = None

    def update_caption(result=None):
        caption = route_caption(edition,selected_route,receiver,result)
        if edition in EXTERNAL:
            available = receiver and 'BT' in selected_route
            audio_path.configure(state='normal' if available else 'disabled', cursor='hand2' if available else '',
                                 takefocus=1 if available else 0, bg='#1b5663' if available else '#0d3458')
            if note.get() in (REPAIR_NOTES['signal'],REPAIR_NOTES['recovered'],REPAIR_NOTES['quiet']):
                note.set('음향 경로를 눌러 현재 출력 신호를 확인하세요.' if available else '음향 경로 변경')
        route.set(caption)

    def expire_signal():
        nonlocal clear_signal
        clear_signal = None
        update_caption()

    def display_route(result=None):
        nonlocal clear_signal
        cancel_signal()
        update_caption(result)
        if receiver and result is not None and 'BT' in selected_route:
            clear_signal = root.after(SIGNAL_MS, expire_signal)

    menu, closing = Event(), Event()
    rect, frame, picture, held = viewport(800, 480), None, None, None
    start, latest, last = monotonic(), 0, 0
    sample_start, displayed, elapsed_ui = start, 0, 0.
    lcd_rate = None
    sent_at = None

    def draw(event=None):
        nonlocal rect, picture
        rect = viewport(canvas.winfo_width(), canvas.winfo_height())
        x, y, w, h = rect
        canvas.coords(standby, x+w//2, y+h//2)
        if frame is not None:
            canvas.itemconfigure(standby, state='hidden')
            scaled = frame if frame.size == (w, h) else frame.resize((w, h), Image.Resampling.BILINEAR)
            picture = (ImageTk.PhotoImage(scaled) if edition == 'reference'
                       else upload_picture(canvas, picture, scaled))
            canvas.coords(screen, x, y)
            canvas.itemconfigure(screen, image=picture)

    def contact(event, phase):
        nonlocal held, sent_at
        if frame is None or closing.is_set() or (held is None) != (phase == 'press'):
            return
        pos = touch(rect, event.x, event.y, held is not None)
        if pos is None or (phase == 'move' and pos == held):
            return
        if phase == 'press':
            sent_at = monotonic()
            pointer.press(pos, projected)
        elif phase == 'release':
            pointer.release(pos)
        else:
            pointer.move(pos)
        held = None if phase == 'release' else pos

    def release(_):
        nonlocal held
        if held is not None:
            pointer.release(held)
            held = None

    canvas.bind('<Configure>', draw)
    for event, phase in (('<Button-1>', 'press'), ('<B1-Motion>', 'move'), ('<ButtonRelease-1>', 'release')):
        canvas.bind(event, lambda e, p=phase: contact(e, p))
    root.bind('<FocusOut>', release)
    reverse, dmb = tk.BooleanVar(), tk.BooleanVar()
    return93 = tk.BooleanVar()

    def send(key):
        nonlocal sent_at
        if frame is None or closing.is_set():
            return
        source=key[0] if isinstance(key,tuple) else key
        media_key=edition!='reference' and source in ('radio-band','radio-seek','radio','dmb','media')
        if reverse.get() and (media_key or key=='current-av' or (key=='menu' and return93.get())):
            note.set('후방 화면 종료 후 다시 눌러 주세요')
            return
        sent_at = monotonic()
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

    media = ('가상 iPod', 'media') if edition == 'reference' else ('현재 미디어', 'current-av')
    rows = [[('내비 메뉴', 'menu'), ('현위치', 'position'), ('목적지', 'destination'),
             ('CLOCK', 'clock_short'), ('시계 길게', 'clock_held'), ('음량 −', 'volume_down'),
             ('음량 +', 'volume_up'), ('후방 진입', 'reverse')],
            [('FM1', ('radio-band', 129)), ('FM2', ('radio-band', 130)), ('AM', ('radio-band', 113)),
             ('이전 방송', ('radio-seek', -1)), ('다음 방송', ('radio-seek', 1)),
             ('DMB', 'dmb'), media, ('전화', 'phone')]]
    for row, keys in enumerate(rows):
        for col, (caption, key) in enumerate(keys):
            buttons.columnconfigure(col, weight=1, uniform='key')
            button = tk.Button(buttons, text=caption, command=lambda k=key: send(k),
                               bg='#233f5d', fg='white', relief='flat', activebackground='#467db2',
                               activeforeground='white', pady=4, bd=0)
            button.grid(row=row, column=col, padx=2, pady=2, sticky='ew')
            if key=='menu':
                navi_button=button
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
            machine(edition, messages, pointer, menu, closing, panel, folder, idle)
        except Exception as exc:
            if live:
                metric('startup failure', type(exc).__name__)
            else:
                traceback.print_exc()
            messages.put(('failed', str(exc) or type(exc).__name__))
        else:
            messages.put(('finished', None))

    def poll():
        nonlocal selected_route, receiver, refresh, map_device, waiting, claim
        nonlocal recovering, usb_busy, claiming, recovery_note, return_ticket, parked_owner
        nonlocal frame, latest, last, sample_start, displayed, elapsed_ui, sent_at, projected, lcd_rate
        try:
            n = 0
            while True:
                if event_loop and n >= 32:
                    return True
                kind, data = messages.get_nowait()
                n += 1
                if installed_test is not None and kind in ('consent','navigation_ready','standby','projection_active','fault'):
                    installed_test.observe(kind,data)
                if kind == 'frame':
                    begin = monotonic()
                    raw = data[0]
                    if edition != 'reference' and len(raw) == 1152015 and raw.startswith(b'P6\n800 480\n255\n'):
                        frame = Image.frombytes('RGB', (800, 480), memoryview(raw)[15:])
                    else:
                        frame = Image.open(BytesIO(raw)).convert('RGB')
                    draw()
                    end = monotonic()
                    elapsed_ui += end - begin
                    displayed += 1
                    if event_loop:
                        messages.drew(data[1])
                    if sent_at is not None and data[1] >= sent_at:
                        metric('next-screen-ms', round(1000*(end-sent_at)))
                        sent_at = None
                elif kind == 'heartbeat':
                    guest, contacts = data
                    now = monotonic()
                    rate = '' if lcd_rate is None else f'  ·  {lcd_rate:.1f} fps'
                    timing.set(f'CE {guest:,}초  ·  터치 {contacts:,}{rate}')
                    if now - last > 20:
                        metric('heartbeat', round(now-start), guest, contacts)
                        last = now
                    if now - sample_start >= 10:
                        lcd_rate = displayed/(now-sample_start)
                        metric('display90', round(now-start, 1), displayed, round(elapsed_ui*1000))
                        if event_loop:
                            metric('present94', *messages.report())
                            metric('stalls94', *messages.stall_report())
                        sample_start, displayed, elapsed_ui = now, 0, 0.
                    if not latest:
                        note.set('순정 부팅 중  ·  동의 버튼 활성화 대기')
                    latest = guest + 1
                elif kind == 'consent':
                    note.set('동의 버튼 활성화  ·  화면에서 직접 눌러 주세요')
                elif kind == 'navigation_ready':
                    note.set('내비 준비 완료  ·  홈과 지도는 화면에서 전환하세요')
                    if waiting:
                        connection.set(recovery_note or '홈 준비  ·  실폰 사용 시 아래 폰 연결을 누르세요')
                    elif live and not projected:
                        connection.set('시험폰 확인  ·  홈 오른쪽 위 Android Auto로 시작')
                    metric('navigation ready')
                elif kind == 'park95' and edition in ('bt-status',*INSTALLED):
                    return_ticket = data
                    sync_usb()
                elif kind == 'parked95' and edition in ('bt-status',*INSTALLED):
                    parked_owner = data
                elif kind == 'park95_done' and edition in ('bt-status',*INSTALLED):
                    claiming = False
                    note.set(data)
                    if waiting:
                        connection.set(data)
                        recovery_note=data
                        root.title(standby_title)
                    sync_usb()
                elif kind == 'standby' and edition in WAITING:
                    claim = data
                    waiting = claim is not None
                    claiming = False
                    usb.configure(text='폰 연결' if waiting else 'USB 재연결')
                    sync_usb()
                    if not waiting:
                        parked_owner = None
                        root.title(title)
                        note.set('실폰 확인  ·  홈에서 Android Auto를 시작하세요')
                    elif note.get().startswith('실폰 확인 중'):
                        note.set('연결 대기  ·  실폰 창은 한 번에 하나만 연결됩니다')
                elif kind == 'usb_session94' and live:
                    usb_busy = data
                    sync_usb()
                elif kind == 'relink94' and edition in WAITING:
                    recovering = False
                    sync_usb()
                    if waiting and not closing.is_set():
                        note.set(data)
                        recovery_note = data
                        connection.set(data)
                elif kind == 'projection_active':
                    projected = data
                    if live:
                        sync_usb()
                elif kind == 'bt_open' and edition in EXTERNAL:
                    # A successful request does not establish that audio is playing.
                    if data in BT_OPEN_NOTES and not closing.is_set():
                        if note.get() != REPAIR_NOTES['restore-error']:
                            note.set(BT_OPEN_NOTES[data])
                elif kind == 'bt_control' and edition in EXTERNAL:
                    refresh = data
                    bt_retry.configure(state='normal' if refresh else 'disabled')
                    bt_repair.configure(state='normal' if refresh and receiver else 'disabled')
                    if not refresh and note.get() == BT_LOST:
                        note.set(BT_ENDED)
                    if refresh and note.get().startswith('BT 수신기 다시 연결 중'):
                        note.set(BT_REQUESTED)
                elif kind == 'bt_repair' and edition in EXTERNAL:
                    result = data if data in REPAIR_NOTES else 'unavailable'
                    metric('sink92', result)
                    display_route(result)
                    if result == 'checking':
                        bt_repair.configure(state='disabled')
                        if projected:
                            note.set(REPAIR_NOTES[result])
                    else:
                        bt_repair.configure(state='normal' if refresh and receiver else 'disabled')
                        if note.get().startswith('BT 소리 확인 중') or result == 'restore-error':
                            note.set(REPAIR_NOTES[result])
                elif kind in ('route', 'receiver'):
                    if kind == 'route':
                        if data!=selected_route:
                            expire_levels()
                        selected_route = data
                    else:
                        previous, receiver = receiver, data
                        if not receiver:
                            expire_levels()
                        if edition in EXTERNAL:
                            bt_repair.configure(state='normal' if refresh and receiver else 'disabled')
                            if projected and 'BT' in selected_route and not closing.is_set():
                                current = note.get()
                                if not receiver and (previous or current == BT_LOST):
                                    if current not in (*BT_OPEN_NOTES.values(),REPAIR_NOTES['restore-error'],
                                                        REPAIR_NOTES['protected']):
                                        note.set(BT_LOST if refresh else BT_ENDED)
                                elif receiver and current in (BT_LOST,BT_ENDED,BT_REQUESTED,*BT_OPEN_NOTES.values()):
                                    note.set(BT_READY)
                    display_route()
                elif kind == 'fault':
                    if connection.get() != CABLE_STATUS or not data.startswith(('AA 시작 중 USB 응답 지연',
                                                                               'AA 버전 응답 지연')):
                        note.set(data)
                elif kind == 'usb':
                    from gd13my_usb_pc import VERSION_CABLE
                    if data == VERSION_CABLE:
                        connection.set(CABLE_STATUS)
                        note.set(CABLE_ACTION)
                    else:
                        if note.get() == CABLE_ACTION:
                            note.set('USB 상태 변경  ·  연결 상태를 확인하세요')
                        connection.set(data)
                    if edition in INSTALLED and data.startswith('WinCE에서 실폰 Android Auto 버전 응답 수신'):
                        metric(version+' phone version reply')
                    if data.startswith(('WinCE 인증', 'WinCE에서 Android Auto 영상', '실폰 버전', 'WinCE TLS',
                                        'WinCE Android Auto 영상', 'Android Auto 연결 실패')):
                        metric('AA90', data)
                elif kind == 'sound':
                    if '오류' in data:
                        note.set('오디오 장치 오류  ·  Windows 재생 장치 확인')
                elif kind == 'host_gl':
                    map_device = 'GPU 지도' if data[0] == 'hardware' else 'SW 지도'
                    device.set(map_device + ('  ·  AA 대기' if edition in PLANAR else '  ·  AA SW'))
                    metric('map GL', data[0])
                elif kind == 'codec92' and edition in PLANAR:
                    device.set(map_device + '  ·  ' + data)
                elif kind == 'map_return93' and edition=='bt-status':
                    return93.set(data)
                    navi_button.configure(text='AA 복귀 (F2)' if data else '내비 메뉴',
                                          bg='#205c94' if data else '#233f5d')
                elif kind == 'menu':
                    note.set(data)
                elif kind == 'failed':
                    cancel_signal()
                    messagebox.showerror('OASIS 90', '가상 CE 실행 또는 저장 오류\n' + data)
                    root.destroy()
                    return
                elif kind == 'finished':
                    cancel_signal()
                    root.destroy()
                    return
        except Empty:
            if not event_loop:
                root.after(16, poll)

    def close():
        expire_levels()
        closing.set()
        if idle is not None:
            idle.activity.set()
        note.set('종료와 상태 저장 중')

    def sync_usb():
        enabled = not (closing.is_set() or claiming or recovering or usb_busy or projected)
        enabled = enabled and (not waiting or claim is not None)
        usb.configure(state='normal' if enabled else 'disabled')
        if edition in WAITING:
            if waiting or return_ticket is not None:
                repair.configure(text='USB 복구' if waiting else 'USB 반환',
                                 state='normal' if enabled else 'disabled')
                if not repair.winfo_manager():
                    repair.pack(side='right', padx=4)
            else:
                repair.pack_forget()

    def restore_usb():
        nonlocal recovering, claiming
        if claiming or recovering or usb_busy or projected or closing.is_set():
            return
        if not waiting:
            if return_ticket is not None and not reverse.get():
                claiming=True
                sync_usb()
                panel.put(('park95',return_ticket))
                if idle is not None:
                    idle.activity.set()
                note.set('AA 종료와 USB 사용 상태 확인 중')
            return
        if claim is None:
            return
        from oasis92_relink import for_standby
        recovering = True
        connection.set('USB 복구 중  ·  폰 상태 확인')
        sync_usb()
        note.set('삼성폰 확인 중  ·  일반 USB로 복귀 시도')
        try:
            Thread(target=for_standby, args=(messages, closing, parked_owner), daemon=False).start()
        except RuntimeError:
            recovering = False
            sync_usb()
            connection.set('복구 작업을 시작하지 못했습니다.')
            note.set('복구 작업을 시작하지 못했습니다.')

    def request_usb():
        nonlocal claiming, recovery_note
        if recovering or claiming or projected or usb_busy or closing.is_set():
            return
        if not waiting:
            send('usb')
        elif claim is not None:
            claiming = True
            recovery_note = ''
            connection.set('실폰 연결 확인 중')
            sync_usb()
            note.set('실폰 확인 중  ·  USB 사용 상태 확인')
            claim()

    if live:
        usb = tk.Button(bar, text='폰 연결' if waiting else 'USB 재연결', command=request_usb,
                        bg='#254563', fg='white', relief='flat', bd=0, state='disabled' if waiting else 'normal')
        usb.pack(side='right', padx=4)
        if edition in WAITING:
            repair = tk.Button(bar, text='USB 복구', command=restore_usb, bg='#254563',
                               fg='white', relief='flat', bd=0, state='disabled')
    root.protocol('WM_DELETE_WINDOW', close)
    if installed_test is not None:
        installed_test.start(root,closing,lambda: frame,usb,pointer)
    if event_loop:
        from oasis94_present import Present
        messages = Present()
    try:
        Thread(target=worker, daemon=False).start()
        if event_loop:
            messages.loop(root,poll,wake=ready_trial(edition))
        else:
            poll()
            root.mainloop()
    finally:
        expire_levels()
        if event_loop:
            closing.set()
            if idle is not None:
                idle.activity.set()
            messages.close()
        # Repeated desktop launches must not leave a recursive closure
        # retaining Tk variables for collection on a future ARM thread.
        del poll


if __name__ == '__main__':
    mode=sys.argv[1] if len(sys.argv)==2 else 'enhanced'
    launch(mode,event_loop=present_trial(mode))
