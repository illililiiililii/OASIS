"""PC only. One enrolled handset, no USB storage, persistent overlay or capture."""
from hashlib import sha256
from time import monotonic, process_time
from collections import Counter
from threading import Lock
import re

_log = Lock()


def metric(*values):
    with _log:
        print(' '.join(map(str, values)), flush=True)


DRIVER90 = 'a0e7d5b410e70a04e9290fefda6bb3723b8733f7d64736817b0da639dfb47781'


IDLE90 = 'bb38acb48ec0bf993695838b9edf6644ba355645cdbd8ff4758d788caadd9c94'


EXTERNAL91 = ('f48b4f8ca98c6f3f9182cceea41fab12161e2354efa6490ca7b28042f810a877', 259072)


WHY92 = ('b81dd4aaae87c328f6b800487215a65b713db69205705af7353a03465f1a415d',259584)


PACKED92 = ('910130ea1a1ea76ae94a76360d4e0ae9c7bf34c09b9d8ffc52b9e89ad41381e2',259072)


PROMPT92 = ('1bea664328e58ff6cb14c3cf9a6a11490e1e259b540de71f9226f5b53eb1c47e',259584)


CARRY93 = ('e002ba3087beb11270af56d9e7d3f4dc65f074b52a4ef817f8556698d7771f2e',259584)


PRESSURE94 = ('ecec9156797945b79352d719a265311bd2483deaae70c02d885ba71b5d8d5c1f',260096)


RETURNED96 = ('c4e5345004f0b31a20530299cb854e8639f8b2276a5584e11079d5f41ea9030d',264704)
AHEAD96 = ('ce6404aebb31456a7e1326e0da6fec377df492979571b66732101bf608091f5b',264192)
RING95 = ('10402f758e829a680f2d04313990be6f8fc749371d7251b21c3a6ca84ffc7780',262656)
COMBINED95 = ('3081bfa3f7b44116557904327b1ec1832a96211f2de47b72daaccaa9daab2346',262144)
PRIME95 = ('0f3b444ceab60bbe3fef1638d14c5a04f4d3acf44133bd06ac8716edd76f0418',262144)
NAVI95 = ('77c21b8df191f02a4b9f0a0f87b8ff0176de9571417a4d82cc32a8d3eace6a6e',261632)
READY95 = ('1ea91eae9ecb37db96fc98da05e4473c4caa5cfefc8292f690ebe7b53c5f7d90',260608)
RETRY94 = ('efe038e2a0e8c79802f24e3ec9f23a77cba88dc3de1a1f34426b67288ec1c2fa',260608)


def driver90(*, idle=False, external=False, why=False, packed=False, prompt=False, carry=False, pressure=False, retry=False, ready=False, navi=False, prime=False, combined=False, ring=False, ahead=False, returned=False):
    from oasis90_drive import WORK
    if returned and not ahead:
        raise ValueError('PC returned headers require the ahead trial')
    if ahead and not ring:
        raise ValueError('PC prompt requires ring ownership')
    if ring and not combined:
        raise ValueError('PC52 header waiting requires the combined trial')
    if combined and not prime:
        raise ValueError('PC52 combined focus requires staged playback')
    if prime and not navi:
        raise ValueError('PC52 prompt staging requires navigation focus')
    if navi and not ready:
        raise ValueError('PC52 navigation trial requires mixer readiness')
    if ready and not retry:
        raise ValueError('PC52 mixer readiness requires bounded WaveOut retry')
    if retry and not pressure:
        raise ValueError('PC52 WaveOut retry requires pressure trial')
    if pressure and not carry:
        raise ValueError('PC52 guidance trial requires carry cadence')
    if carry and not prompt:
        raise ValueError('PC prompt-only cadence required')
    if prompt and not packed:
        raise ValueError('separate packed guidance desktop required')
    if packed and not why:
        raise ValueError('PC direct BT status required')
    if why and not external:
        raise ValueError('PC BT exit status only')
    if external and idle:
        raise ValueError('separate comparison builds')
    file = WORK.parent/('returned96' if returned else 'ahead96' if ahead else 'ring95' if ring else 'combined95' if combined else 'prime95' if prime else 'navi95' if navi else 'ready95' if ready else 'retry94' if retry else 'pressure94' if pressure else 'carry93' if carry else 'prompt92' if prompt else 'packed92' if packed else 'why92' if why else 'external91' if external else 'idle' if idle else 'bt')/'stream23/isolated-field-diagnostic-batch/i30usb.dll'
    if file.resolve() != file or not __debug__:
        raise ValueError('PC 드라이버 경로 확인 필요')
    data = file.read_bytes()
    expected = RETURNED96 if returned else AHEAD96 if ahead else RING95 if ring else COMBINED95 if combined else PRIME95 if prime else NAVI95 if navi else READY95 if ready else RETRY94 if retry else PRESSURE94 if pressure else CARRY93 if carry else PROMPT92 if prompt else PACKED92 if packed else WHY92 if why else EXTERNAL91 if external else (IDLE90, 259072) if idle else (DRIVER90, 258560)
    if (sha256(data).hexdigest(), len(data)) != expected:
        raise ValueError('PC 드라이버 대조 실패')
    return data


def enroll(image, parts, sectors, *, usb_audio, idle=False, external=False, why=False, packed=False, prompt=False, carry=False,
           pressure=False, retry=False, ready=False, navi=False, prime=False, combined=False, ring=False, ahead=False, returned=False):
    from check89_live import mount
    from oasis88_package import DYNAMIC
    from phone20 import bench_files
    from verify_ce_ddraw_output import require_revocation
    from pathlib import Path
    import os

    root = '/Application/NAVI/'
    if not __debug__:
        raise ValueError('검증 기능이 필요합니다')
    with mount(image, parts, sectors, 0) as fs:
        for name in ('i30usb.dll', 'i30nav.dll', 'i30sf9.dll', 'i30lc50.dll'):
            pin, = [v for p, v in DYNAMIC.items() if p.name == name]
            assert sha256(fs.readbytes(root + name)).hexdigest() == pin
        require_revocation(fs.readbytes(root+'i30ddraw.dll'), Path(os.environ['GD13MY_HOME_EXPORTS']))
        assert all(not fs.exists(root + n) for n in ('VID23.PC', 'Swap58.PC', 'i30-aare-ca.der',
                                                      'i30-aare-ca.pem', 'i30-aare-peer-sha256.txt'))
    # Same two enrolled inputs as the reviewed A009 service workflow.
    # The driver's pinned trust and peer policy remain in force.
    if why and usb_audio:
        raise ValueError('separate desktop audio path')
    dll = driver90(idle=idle, external=external, why=why, packed=packed, prompt=prompt, carry=carry,
                   pressure=pressure, retry=retry, ready=ready, navi=navi, prime=prime, combined=combined, ring=ring, ahead=ahead, returned=returned)
    files = bench_files()
    try:
        names = ('i30-aare-client.pem', 'i30-aare-client-key.pem')
        with mount(image, parts, sectors, 0, True) as fs:
            with fs.openbin(root+'i30usb.dll', 'r+') as stream:
                assert stream.write(dll) == len(dll)
            for name in names:
                assert files[name] and not fs.exists(root+name)
                fs.writebytes(root+name, files[name])
        with mount(image, parts, sectors, 0) as fs:
            assert fs.readbytes(root+'i30usb.dll') == dll
            for name in names:
                if fs.readbytes(root+name) != files[name]:
                    raise ValueError('등록 자료 대조 실패')
    finally:
        files.clear()
    with mount(image, parts, sectors, 2, True) as fs:
        assert not fs.exists('/i30-aa-neon-bgra.opt') and not fs.exists('/i30-aa-accel.opt')
        marker = '/i30-aa-usb-audio.opt'
        if fs.exists(marker):
            if not fs.isfile(marker) or fs.readbytes(marker) != b'':
                raise ValueError('기존 음향 설정 대조 실패')
            if not usb_audio:
                fs.remove(marker)
        elif usb_audio:
            fs.writebytes(marker, b'')
    with mount(image, parts, sectors, 2) as fs:
        assert fs.isfile(marker) == usb_audio and fs.exists(marker) == usb_audio


def connect(stack, messages, port=None):
    from contextlib import ExitStack
    from oasis92_relink import ownership,Blocked,LOCK
    from oasis90_drive import WORK
    if WORK/'phone.lock' != LOCK:
        raise ValueError('실폰 작업 경로를 확인하세요.')
    try:
        owner=stack.enter_context(ownership(LOCK,create=True))
    except Blocked as e:
        raise ValueError('실폰 창이 열려 있습니다. 기존 창을 사용하세요.') from e
    owner.devices=stack.enter_context(ExitStack())
    return _claim(owner.devices,messages,port,owner)


def reclaim(stack,messages,owner):
    from oasis92_relink import Blocked
    if not owner.gate.acquire(blocking=False):
        raise ValueError('USB 복구가 끝난 후 다시 눌러 주세요.')
    try:
        owner.verify()
        phone=_claim(stack,messages,None,owner)
        owner.parked=False
        return phone
    except Blocked as exc:
        raise ValueError(str(exc)) from exc
    finally:
        owner.gate.release()


def _revalidate102(phone,candidate):
    from i30_receiver.usb_pc import TransportError
    from oasis92_relink import approved102,Blocked
    try:
        fresh=approved102(phone.backend.devices,port=phone.requested_port)
        if fresh!=candidate:
            raise Blocked('확인 중 장치가 변경되었습니다.')
    except Blocked as exc:
        raise TransportError(str(exc)) from exc
    except Exception:
        raise TransportError('시험폰을 다시 확인할 수 없습니다.') from None


def _claim(stack,messages,port,owner):
    from oasis_live_phone import Samsung
    from oasis58_live import config80
    from i30_receiver.usb_pc import TransportError
    from gd13my_usb_pc import PyUsb,libusb_path
    from oasis92_relink import approved102,Blocked,NORMAL
    try:
        candidate=approved102(PyUsb(libusb_path()).devices,port=port)
    except Blocked as exc:
        raise ValueError(str(exc)) from exc
    except Exception:
        raise ValueError('승인된 시험폰과 연결 상태를 확인하세요.') from None
    if (candidate.vendor,candidate.product)!=NORMAL:
        raise ValueError('기존 연결 상태를 확인하세요. 사용 중인 AA 세션은 유지합니다.')
    port=candidate.port
    phone = Samsung(port)
    phone.before_open=lambda device:_revalidate102(phone,device)
    phone.desktop_owner=owner
    stack.callback(phone.shutdown)
    phone.status = lambda s: messages.put(('usb', s))
    try:
        phone.require_normal()
        if list(phone.backend.devices())!=[candidate]:
            raise ValueError('확인 중 장치가 변경되었습니다.')
        config80(phone)
    except (ValueError, TransportError) as e:
        raise ValueError(f'삼성폰 일반 USB 모드와 포트 {port}, WinUSB 또는 ADB 점유를 확인하세요.') from e
    messages.put(('usb', f'삼성폰 {port} 확인  ·  동의 후 홈의 Android Auto를 눌러 주세요'))
    return phone


def refresh_bt91(proc, *, sound=False, closed=False):
    """One byte on the original child pipe. No ADB, USB reset or media key."""
    if proc.poll() is not None or (sound and closed):
        return False
    try:
        if proc.stdin.write(b'S' if sound else b'C' if closed else b'R') != 1:
            return False
        proc.stdin.flush()
        return True
    except (OSError, ValueError):
        return False


def bt_open_status(line):
    # Only report the enum. Never copy a WinRT device name or free-form text.
    parts = line.split()
    if len(parts) != 4 or parts[0] != b'open' or parts[2] != b'state':
        return None
    return {b'Success': 'accepted', b'RequestTimedOut': 'timeout',
            b'DeniedBySystem': 'denied', b'UnknownFailure': 'failed'}.get(parts[1], 'failed')


def receive_bt91(messages, *, guarded=False):
    """Keep the already paired, USB-matched Windows receiver open with this desktop."""
    from pathlib import Path
    from threading import Thread
    import os
    import subprocess
    exe = Path(os.environ['WINDIR']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    script = Path(__file__).resolve().with_name('oasis63_receiver.ps1')
    args = [str(exe), '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'RemoteSigned',
            '-File', str(script), '-Open', '-DesktopOwner', str(os.getpid()), '-DesktopInput']
    if guarded:
        args.append('-GuardedRepair')
    env = os.environ.copy()
    env['PSModulePath'] = os.pathsep.join([str(exe.parent/'Modules'),
                                          str(Path(os.environ['ProgramFiles'])/'WindowsPowerShell/Modules')])
    def watch():
        try:
            with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as proc:
                opened = None
                def manual(*, sound=False, closed=False):
                    return refresh_bt91(proc, sound=sound, closed=closed or (not sound and opened is False))
                for line in proc.stdout:
                    if line.startswith(b'open '):
                        status = bt_open_status(line)
                        if status:
                            messages.put(('bt_open', status))
                    elif line.strip() == b'receiver manual':
                        messages.put(('bt_control', manual))
                    elif line.startswith(b'repair '):
                        result = line[7:].strip().decode('ascii', errors='ignore')
                        messages.put(('bt_repair', result))
                    elif line.strip() == b'receiver released':
                        opened = None
                        messages.put(('bt_control', None))
                        messages.put(('receiver', False))
                        metric('A2DP91', 'released')
                    elif line.startswith(b'receiver Opened '):
                        opened = True
                        metric('A2DP91', 'open')
                        messages.put(('receiver', True))
                    elif line.startswith(b'receiver Closed '):
                        opened = False
                        metric('A2DP91', 'closed')
                        messages.put(('receiver', False))
        except OSError:
            pass
        metric('A2DP91', 'ended')
        messages.put(('bt_control', None))
        messages.put(('receiver', False))
    Thread(target=watch, name='oasis-a2dp', daemon=True).start()


def fast_lcd(guest):
    from oasis89_rgb import Native89
    from view_gd13my import configure_fast_scanout

    guest.display._native89 = Native89(compact90=True)
    guest.cache90 = configure_fast_scanout(guest, True)
    # Front, color-keyed backdrop and UYVY are polled together in AA.
    # Keep full comparisons for each plane, including alternating buffers.
    guest.cache90.max_entries = 5


def setup(stack, guest, messages, hz, *, service=None):
    from gd13my_guest_audio import GuestAudioSettings, GuestAudioOutput
    from gd13my_guest_phone_guard import install_phone_event_guard
    from gd13my_guest_clock import install_test_filetime
    from i30_receiver.audio_win import WavePlayback

    install_phone_event_guard(guest)
    install_test_filetime(guest, guest_hz=hz, observer=service.bind if service is not None else None)
    assert guest._native_clock is not None and guest.phone_port is not None
    fast_lcd(guest)
    guest.phone_port.controller.packed_irq89 = True
    guest.uart.trace_limit = 64 * 1024**2
    audio = GuestAudioOutput(WavePlayback(), GuestAudioSettings(volume=.35, source='dma'),
                             status=lambda s: messages.put(('sound', s)))
    audio.attach(guest, hz)
    guest.audio_output = audio
    guest.micom.media_changed = guest.stock_media_changed
    guest.micom.beep_trigger = audio.play_micom_effect
    audio.start()
    stack.callback(audio.close)
    codec = 'PC UYVY' if getattr(service,'packed',False) else 'PC I420' if service else 'CE SW'
    metric('AA90 ready |', codec, ', WinUSB, DMA, guarded phone, awaiting authentication')


EVENTS = {
    b'i30 USB attach ready. Connect Samsung phone.': 'attach',
    b'i30 CE Android Auto AUTH_COMPLETE sent.': 'tls',
    b'i30 CE Android Auto encrypted service discovery request received.': 'request',
    b'i30 CE audio route: Android Auto USB.': 'usb',
    b'i30 CE audio route: stock Bluetooth.': 'bt',
    b'i30 CE authenticated service discovery completed.': 'auth',
    b'i30 CE projection frame presented.': 'frame',
    b'i30 CE projection released the display.': 'release',
    b'i30 CE projection resumed on its authorized surface.': 'resume',
    b'i30 CE projection yielded to the stock display.': 'yield',
    b'i30 CE TLS handshake rejected or interrupted.': 'rejected',
    b'i30 CE service discovery incomplete.': 'incomplete',
    b'i30 CE TLS USB read interrupted while waiting for the phone.': 'read',
    b'could not receive a protected AAP message': 'receive',
    b'USB receive interrupted by projection output failure': 'output',
    b'OASIS authenticated GOODBYE reply.': 'goodbye',
    b'O62 quiet ping': 'background-ping',
    b'O62 quiet echo': 'background-echo',
    b'O61 release': 'cleanup',
    b'F58 D frame': 'sw-picture',
    b'i30 CE USB read deadline reached.': 'read-timeout',
    b'i30 CE USB write deadline reached.': 'write-timeout',
    b'i30 CE USB deadline stage=version.': 'version-timeout',
    b'USB accessory found, but the version request failed.': 'version-failed',
    b'i30 CE USB transfer error: 0x': 'transfer',
    b'i30 CE USB transfer submission failed.': 'submit',
    b'i30 CE USB transfer cleanup failed.': 'retire',
    b'O91 external music, PCM guidance.': 'external',
    b'O91 focus denied.': 'focus-denied',
    b'O91 focus granted.': 'focus-granted',
    b'O91 focus release.': 'focus-release',
}
# PC-only shutdown categories. Parse only these complete, closed values.
# The driver already identifies the failing operation before cleanup.
EXIT92 = {
    'end-1': 'AA 메시지 수신 중단  ·  USB 연결 확인',
    'end-2': '휴대폰 요청으로 AA 정상 종료',
    'end-3': 'AA 종료 응답 처리 실패  ·  USB 연결 확인',
    'end-4': 'AA 연결 확인 응답 전송 실패',
    'end-5': 'AA 음향 포커스 처리 중단',
    'end-6': 'AA 입력 처리 중단',
    'end-7': 'AA 영상 또는 채널 메시지 처리 중단',
    'end-8': 'AA 화면과 입력 상태 확인 중단',
    'end-9': 'AA 센서 처리 중단',
    'end-A': 'AA 음악 채널 처리 중단',
    'end-B': 'AA 마이크 처리 중단',
    'end-C': 'AA 종료 응답 확인  ·  홈에서 다시 시작 가능',
    'end-D': 'AA 안내음 처리 중단',
}
EVENTS.update({f'O92 end {event[-1]}.'.encode('ascii'):event for event in EXIT92})
PROMPT_STATE92 = {
    'guide-1': '제어 메시지',
    'guide-2': 'PCM 크기',
    'guide-3': '스트림 미시작',
    'guide-4': '출력 권한 없음',
    'guide-5': '출력 대기 상태',
    'guide-6': '버퍼 가득 참  ·  홈에서 AA 다시 실행',
    'guide-7': '수신 처리',
}
EVENTS.update({f'O92 guide {event[-1]}.'.encode('ascii'):event for event in PROMPT_STATE92})
# Failure-only admission state from the independent PC guidance trial.
# Keep the original guide-6 / end-D markers and session handling intact.
EVENTS[b'O95 ring waited.']='ring-waited'
ROOM95 = {'H':'header','T':'tail','M':'mixed','B':'busy','N':'skipped','W':'blocked','Q':'depth','C':'capacity'}
EVENTS.update({f'O95 room {key}.'.encode('ascii'):'room-'+label for key,label in ROOM95.items()})
MAP_MARKS93 = {
    b'O62 park\r\n':'map-park', b'O89 identity\r\n':'map-owner',
    b'O63 display\r\n':'map-blocked', b'O62 resume\r\n':'map-resuming',
    b'O63 child\r\n':'map-child', b'O63 created\r\n':'map-created',
    b'O63 shot\r\n':'map-left',
}
EVENTS.update({f'O95 focus {kind}.'.encode('ascii'):'request-'+kind
               for kind in ('media','transient','navigation','combined','fallback')})
EVENTS.update(MAP_MARKS93)
MARK = re.compile(b'|'.join(map(re.escape, EVENTS)))
TAIL = max(map(len, EVENTS))-1

# The CE reports a reason first, then releases its display. A failed
# output poll can in turn cause the receive loop to return no message.
# A transient transfer error is not a session end. Only present the detail
# when the same attempt subsequently reports a terminal error.
USB_DETAIL = {
    'read-timeout': 'USB 수신 시간 초과',
    'write-timeout': 'USB 전송 시간 초과',
    'transfer': 'USB 장치 전송 오류',
    'submit': 'USB 전송 요청 실패',
    'retire': 'USB 전송 정리 실패',
}
END_NOTES = {
    **EXIT92,
    'version-failed': 'AA 버전 응답 없음  ·  돌아간 뒤 USB를 다시 연결하세요',
    'read': 'TLS 중 폰 USB 응답 중단  ·  돌아가기 후 같은 포트에 재연결',
    'rejected': 'TLS 연결 거절 또는 중단  ·  위 연결 상태 확인',
    'incomplete': '인증 후 서비스 응답 중단  ·  돌아가기 후 AA 다시 실행',
    'receive': 'AA 연결 후 데이터 수신 중단  ·  폰 연결 확인 후 AA 재실행',
    'output': 'AA 화면 출력 처리 중단  ·  돌아가기 후 AA 재실행',
    'goodbye': 'AA 종료 응답 확인  ·  홈에서 다시 시작 가능',
    'release': 'AA 영상 종료  ·  USB와 휴대폰 확인',
}


class MapReturn93:
    """Inform the operator only. Never issue keys, request focus or rebind windows."""
    def __init__(self,messages):
        self.messages=messages
        self.phase=0

    def observe(self,event):
        old=self.phase
        if event in ('attach','release','cleanup','goodbye','frame','resume','map-resuming',
                     'output','version-failed','rejected','incomplete','receive') or event in EXIT92:
            self.phase=0
        elif event=='map-park':
            self.phase=1
        elif event=='yield' and old==1:
            self.phase=2
        elif event in ('map-child','map-created','map-left') and old>=2:
            self.phase=2
        elif event=='map-owner' and old==2:
            self.phase=3
        elif event=='map-blocked' and old==3:
            self.phase=4
        if (old==4)!=(self.phase==4):
            self.messages.put(('map_return93',self.phase==4))


class Live:
    """Parse a bounded overlap once. Never print serial data or message payloads."""
    session94 = None
    park95_enabled = False
    park95_ticket = None

    def park95_observe(self,event):
        if event in ('release','cleanup','version-failed','unprovisioned14','listener-closed95'):
            if self.phone_port.phone is None:
                return
            ticket=object()
        elif event in ('attach','tls','request','auth','frame','resume','yield','retire'):
            if self.park95_ticket is None:
                return
            ticket=None
        else:
            return
        self.park95_ticket=ticket
        self.messages.put(('park95',ticket))

    def park95_from_panel(self,ticket):
        attempts=getattr(self,'usb_recovery_attempts',0)
        self.service_usb_test()
        from view_gd13my import rear_display_busy
        if (not self.park95_enabled or ticket is None or ticket is not self.park95_ticket
                or self.session94 is not False or self.projection is not None
                or getattr(self,'usb_recovery_attempts',0)!=attempts
                or rear_display_busy(self) or not self.phone_port.park()):
            self.messages.put(('park95_done','USB 사용 중  ·  AA 종료 후 홈에서 다시 시도하세요'))
            return
        self.park95_ticket=None
        self.messages.put(('park95',None))
        self.messages.put(('park95_done','USB 반환 완료  ·  USB 복구 후 폰 연결을 누르세요'))

    def reconnect_from_panel(self):
        # A CE-owned USB projection has no Python projection.running flag.
        # Drain serial events on the guest thread before accepting a stale
        # click, even if its Tk notification is still queued.
        if self.session94 is not None:
            attempts = getattr(self, 'usb_recovery_attempts', 0)
            self.service_usb_test()
            if getattr(self, 'usb_recovery_attempts', 0) != attempts:
                return  # A guest recovery was dispatched during this click.
            if self.session94:
                self.messages.put(('menu','AA 사용 중  ·  현재 USB 연결 유지'))
                return
        if self.park95_enabled:
            self.park95_observe('attach')
        super().reconnect_from_panel()

    # Only the PC ring trial reads these already accumulated mixer counters.
    # They describe generated blocks, not the sound heard from a speaker.
    observe_wave95 = False
    previous_wave95 = None

    def measure_wave95(self,now,sound):
        fields=('dma_media_bytes','dma_guidance_bytes','guest_buffers','source_span_frames',
                'partial_blocks','padded_frames','audible_blocks','host_blocks',
                'dropped_source_frames','reset_discard_bytes','output_errors')
        row=tuple(sound.get(key,0) for key in fields)
        if row!=self.previous_wave95:
            self.previous_wave95=row
            metric('wave95',round(now-self.boot_started,3),*row)

    meter90 = 0
    checked90 = 0
    length90 = -1
    counts90 = None
    end90 = None
    prompt92 = None
    map_return93 = None
    detail90 = None
    cleanup90 = False
    awaiting90 = False
    slow90 = False
    video92 = None
    frame_base92 = 0
    spacing92 = None

    def measure92(self, now, *, end=False):
        if self.spacing92 is not None:
            values = self.spacing92.sample(now,end)
            if values is not None:
                metric('spacing92', round(now-self.boot_started,3), *values)

    def publish_frame(self):
        prior = self.last_frame
        result = super().publish_frame()
        now = monotonic()
        if prior is not self.last_frame and self.spacing92 is not None and self.spacing92.lcd is not None:
            self.spacing92.lcd.observed(now)
        # Existing real LCD polls also provide a chance to sample after
        # 5 s. A serial-only 1 Hz opportunity can just miss the deadline.
        # Never modify the guest clock or synthesize missed reports.
        if self.meter90:
            self.report_if_due(now)
        return result

    def report_event90(self, event):
        if event in PROMPT_STATE92:
            self.prompt92 = event
            return
        prompt, self.prompt92 = self.prompt92, None
        if event in USB_DETAIL:
            if not self.detail90:
                self.detail90 = event
            if self.awaiting90 and event == 'read-timeout' and not self.slow90:
                self.slow90 = True
                self.messages.put(('fault', 'AA 시작 중 USB 응답 지연  ·  휴대폰 화면을 확인하세요'))
            return
        if event == 'version-timeout':
            if self.awaiting90:
                self.slow90 = True
                self.messages.put(('fault', 'AA 버전 응답 지연  ·  계속되면 돌아간 뒤 USB 재연결'))
            return
        if self.video92 is not None:
            if event in ('attach','cleanup','release','goodbye'):
                self.frame_base92 = self.video92.decoded
                self.messages.put(('codec92','AA 대기'))
            elif event == 'frame':
                active = self.video92.decoded > self.frame_base92 and self.video92.owner is not None
                self.messages.put(('codec92', 'AA PC' if active else 'AA CE SW'))
        if event == 'attach':
            if self.slow90 and not self.end90:
                self.messages.put(('fault', '새 AA 연결 대기  ·  폰의 안내 확인'))
            self.awaiting90 = True
            self.slow90 = False
        elif event in END_NOTES or event in ('tls', 'request', 'auth', 'frame', 'cleanup'):
            if self.slow90 and event in ('tls', 'request', 'auth'):
                self.messages.put(('fault', 'USB 응답 확인  ·  AA 시작 중'))
            self.slow90 = self.awaiting90 = False
        if event == 'cleanup':
            # The guest emits O61 after clearing its link on BOTH exit paths.
            # The generic release marker is printed only on abnormal exit.
            self.cleanup90 = True
            if not self.end90:
                self.messages.put(('fault', 'AA 종료  ·  홈에서 다시 시작 가능'))
            return
        if event in ('attach', 'tls', 'auth', 'frame'):
            self.detail90 = None
            self.cleanup90 = False
            if self.end90 and event == 'attach':
                self.messages.put(('fault', '새 AA 연결 대기  ·  폰의 안내 확인'))
            self.end90 = None
        if event == 'frame':
            self.messages.put(('fault', 'AA 연결 완료  ·  지도와 앱을 터치하세요'))
        elif event in END_NOTES:
            if event in EXIT92 and self.end90:
                # The specific USB or receive failure takes priority.
                return
            if ((event == 'release' and self.end90)
                    or (event == 'receive' and self.end90 == 'output')
                    or (event == 'rejected' and self.end90 == 'read')):
                return
            self.end90 = event
            note = END_NOTES[event]
            if event == 'end-D' and prompt is not None:
                note += '  ·  ' + PROMPT_STATE92[prompt]
            if self.detail90 and event in ('read', 'receive', 'release', 'incomplete'):
                note = USB_DETAIL[self.detail90] + '  ·  폰 연결 확인 후 AA 재실행'
            self.messages.put(('fault', note))

    def service_usb_test(self):
        super().service_usb_test()
        serial = self.uart.output
        if self.counts90 is None:
            self.counts90 = Counter()
        if len(serial) == self.length90:
            return
        self.length90 = len(serial)
        cleanup = False
        for match in MARK.finditer(serial, self.checked90):
            self.checked90 = match.end()
            event = EVENTS[match.group()]
            if self.map_return93 is not None:
                self.map_return93.observe(event)
            if event.startswith('map-'):
                continue
            self.counts90[event] += 1
            if self.session94 is not None:
                if event in ('attach','tls','auth','frame','resume') and not self.session94:
                    self.session94=True
                    self.messages.put(('usb_session94',True))
                elif event in ('cleanup','release','version-failed') and self.session94:
                    self.session94=False
                    self.messages.put(('usb_session94',False))
            if self.park95_enabled:
                self.park95_observe(event)
            if event == 'sw-picture':
                # CE accepted a software picture with a paint target. This
                # alone proves neither LCD scanout nor an input response.
                self.detail90 = None
                if self.spacing92 is not None and self.spacing92.picture is not None:
                    self.spacing92.picture.observed(monotonic())
                continue
            if event in ('frame','resume'):
                if self.spacing92 is None:
                    from oasis92_spacing import Spacing
                    self.spacing92 = Spacing()
                self.spacing92.begin(monotonic())
            elif event in ('yield','cleanup','release','attach','goodbye'):
                self.measure92(monotonic(),end=True)
            if event == 'cleanup':
                cleanup = True
            metric('AA90', event, self.clock_ticks(), round(monotonic()-self.boot_started, 3))
            if event in ('usb', 'bt'):
                self.messages.put(('route', '음악 요청  ·  ' + ('USB' if event == 'usb' else '순정 BT')))
            if event == 'external':
                self.messages.put(('route', 'BT 음악  ·  USB 안내'))
            if event in ('frame', 'resume', 'release', 'yield', 'incomplete', 'read', 'cleanup', 'goodbye',
                         'version-failed'):
                self.messages.put(('projection_active', event in ('frame', 'resume')))
            self.report_event90(event)
        if cleanup and self.cleanup90:
            # The base viewer already processed this whole batch. Do not
            # replace a newer connection status if attach followed cleanup.
            self.messages.put(('usb', 'Android Auto 종료  ·  순정 조작'))
            self.messages.put(('route', 'AA 대기'))
        self.checked90 = max(self.checked90, len(serial)-TAIL)

    def flush_serial(self):
        super().flush_serial()
        self.report_if_due(monotonic())

    def report_if_due(self, now):
        if now - self.meter90 < 5:
            return
        self.meter90 = now
        self.measure92(now)
        labs = self.lcd_stats
        stats = tuple(sum(phase[k] for phase in labs.values()) for k in ('polls', 'frames', 'capture_seconds'))
        counts = self.counts90 or Counter()
        sound = self.audio_output.snapshot()
        if self.observe_wave95:
            self.measure_wave95(now,sound)
        if self.video92 is not None:
            video = self.video92
            if getattr(video,'packed',False):
                metric('uy92',round(now-self.boot_started,2),video.colors,video.color_miss,round(video.color_ns/1e6,2))
            metric('video92', round(now-self.boot_started, 2), video.opens, video.closes, video.decoded,
                   video.rejected, round(video.decode_ns/1e6,2), round(video.total_ns/1e6,2))
        metric('pictures91', round(now-self.boot_started, 2), counts['sw-picture'], counts['cleanup'])
        metric('live90', round(now-self.boot_started, 2), self.clock_ticks(), self.touch.consumed,
               *stats[:2], round(stats[2], 3), self.cache90.hits, self.cache90.misses,
               round(process_time(), 3), int(self.navigation_ready),
               *(counts[k] for k in ('auth', 'frame', 'release', 'rejected')),
               *(sound.get(k, 0) for k in ('dma_media_bytes', 'dma_guidance_bytes', 'host_blocks', 'output_errors')))
