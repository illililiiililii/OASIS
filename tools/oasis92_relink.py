"""One explicit PC recovery from a stranded AOA session, before phone ownership."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from threading import Lock

from oasis62_audio import KIT, PINS, PORT, summarize

ROOT=Path(__file__).resolve().parents[2]
LOCK=ROOT/'Workspace/astra90/operator/phone.lock'
NORMAL=(0x04e8,0x6860)
ACCESSORY=(0x18d1,0x2d01)
PORTS=('1-1','1-2')
PHONE_PIN=LOCK.with_name('approved-phone102.sha256')


class Blocked(Exception):
    """Show only fixed, actionable operator messages."""


def target(rows,port='1-1'):
    if port not in PORTS:
        raise Blocked('승인된 USB 포트 1-1 또는 1-2를 확인하세요.')
    choices=[d for d in rows if d.port==port or (d.vendor,d.product) in (NORMAL,ACCESSORY)]
    if len(choices)!=1:
        raise Blocked('승인된 시험폰 한 대만 연결하세요.')
    device,=choices
    kind=device.vendor,device.product
    if device.port!=port or device.mass_storage or kind not in (NORMAL,ACCESSORY):
        raise Blocked('지정된 삼성폰과 USB 포트 1-1 또는 1-2를 확인하세요.')
    return device


def quiet(audio,usb):
    state=summarize(audio)
    modes=re.findall(r'(?im)^[ \t]*(?:-[ \t]+)?Actual mode\s*=\s*(MODE_\w+)\b',audio)
    if (modes!=['MODE_NORMAL'] or not state['players'] or state['players']['started']
            or re.search(r'(?im)piid:.*state:started\b',audio)):
        return False
    rows={line.strip() for line in usb.splitlines()}
    return {'screen_locked=false','current_functions=ACCESSORY','current_functions_applied=true',
            'connected=true','configured=true'}<=rows and 'screen_locked=true' not in rows


class _Owner:
    """Keep the OS byte lock alive through the last in-window worker."""
    def __init__(self,path):
        self.path=path
        self.gate=Lock()
        self.active=True
        self.parked=False

    def verify(self):
        if not self.active or self.path!=LOCK or not self.parked:
            raise Blocked('기존 실폰 창의 USB 반환 상태를 확인하세요.')


@contextmanager
def ownership(path,*,create=False):
    from msvcrt import locking,LK_NBLCK
    with path.open('a+b' if create else 'r+b') as lock:
        lock.seek(0,2)
        try:
            locking(lock.fileno(),LK_NBLCK,1)
        except OSError as e:
            raise Blocked('실폰 창이 USB를 사용 중입니다. 현재 연결을 유지합니다.') from e
        # The handle stays open across enumeration, switch and server shutdown.
        owner=_Owner(path)
        try:
            yield owner
        finally:
            with owner.gate:
                owner.active=False


def call(*cmd,transition=False):
    # Android's svc can print the normal USB function list to System.err.
    # Capture that one read-only query separately, never mix streams.
    functions=cmd[-4:]==('shell','svc','usb','getFunctions')
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE if functions else subprocess.DEVNULL,
                     stdin=subprocess.DEVNULL,timeout=16,creationflags=subprocess.CREATE_NO_WINDOW)
    if p.returncode and not (transition and p.returncode==255):
        raise Blocked('이미 승인된 폰의 USB 상태와 잠금 해제를 확인하세요.')
    if functions:
        values=[buf for buf in (p.stdout,p.stderr) if buf]
        if len(values)!=1 or values[0] not in (b'accessory',b'accessory\n',b'accessory\r\n'):
            raise Blocked('삼성폰 액세서리 모드를 명확하게 확인하지 못했습니다.')
        return 'accessory'
    return p.stdout.decode('utf8','replace').strip()


def identity102(device):
    """Compare only the locally enrolled parent. Do not log raw hardware IDs."""
    query=r"""$ErrorActionPreference='Stop'
    $p=@(Get-CimInstance Win32_PnPEntity -Filter "PNPClass IS NOT NULL" | Where-Object {
        $_.PNPDeviceID -match '^USB\\VID_(04E8&PID_6860|18D1&PID_2D01)\\' -and $_.Present
    })
    if ($p.Count -ne 1 -or $p[0].Status -ne 'OK' -or $p[0].Name -notlike 'SAMSUNG*'){exit 1}
    $parts=$p[0].PNPDeviceID.ToUpperInvariant().Split('\')
    if ($parts.Count -ne 3 -or $parts[2] -notmatch '^[A-Z0-9]{6,40}$'){exit 1}
    $digest=[Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::ASCII.GetBytes($parts[2]))
    $parts[1]+' '+[BitConverter]::ToString($digest).Replace('-','').ToLowerInvariant()
    """
    if PHONE_PIN.resolve()!=PHONE_PIN or not PHONE_PIN.is_file() or PHONE_PIN.stat().st_size!=64:
        raise Blocked('승인된 시험폰 확인 자료가 없습니다.')
    pin=PHONE_PIN.read_text(encoding='ascii')
    match=call('powershell.exe','-NoProfile','-NonInteractive','-Command',query)
    if not re.fullmatch('[a-f0-9]{64}',pin) or match!=f'VID_{device.vendor:04X}&PID_{device.product:04X} {pin}':
        raise Blocked('기존 시험폰과 일치하지 않습니다. USB를 변경하지 않았습니다.')


def approved102(inventory,*,port=None):
    rows=list(inventory())
    phones=[d for d in rows if (d.vendor,d.product) in (NORMAL,ACCESSORY)]
    if len(phones)!=1:
        raise Blocked('승인된 시험폰 한 대를 확인하세요.')
    chosen=phones[0].port if port is None else port
    first=target(rows,chosen)
    identity102(first)
    if first!=target(inventory(),chosen):
        raise Blocked('확인 중 장치가 바뀌어 연결을 중단했습니다.')
    return first


def preflight():
    for name,digest in PINS.items():
        if sha256((KIT/name).read_bytes()).hexdigest()!=digest:
            raise Blocked('검증한 PC 도구와 파일이 다릅니다.')
    # Refuse another phone trial or an existing ADB server. No process stops.
    check=r"""$ErrorActionPreference='Stop'
    $busy=Get-CimInstance Win32_Process | Where-Object {
        $_.Name -eq 'adb.exe' -or ($_.Name -in 'python.exe','pythonw.exe' -and
        $_.CommandLine -match '(oasis\S*live\S*\.py|--samsung|--phone\b|--live-phone\b)')
    }
    if ($busy) { 'busy' } else { 'free' }"""
    if call('powershell.exe','-NoProfile','-NonInteractive','-Command',check)!='free':
        raise Blocked('다른 실폰 작업 또는 ADB가 실행 중입니다. 연결을 유지합니다.')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',PORT))


@contextmanager
def own_server():
    preflight()
    base=(str(KIT/'adb.exe'),'-P',str(PORT))
    call(*base,'start-server')
    try:
        time.sleep(2)
        def shell(*args):
            return call(*base,'-d','shell',*args,transition=args==('svc','usb','setFunctions'))
        yield shell
    finally:
        call(*base,'kill-server')


def recover(inventory,mode,server,wait,*,closing=None,port='1-1',verify=None):
    if not __debug__ or (closing is not None and closing.is_set()):
        raise Blocked('창 종료 중에는 USB 복구를 시작하지 않습니다.')
    first=target(inventory(),port)
    if verify is not None:
        verify(first)
    if (first.vendor,first.product)==NORMAL:
        if mode()!='normal':
            raise Blocked('삼성폰 일반 모드를 확인하지 못했습니다.')
        return 'ready'
    if mode()!='accessory':
        raise Blocked('PC와 휴대폰의 USB 상태가 일치하지 않습니다.')
    with server() as shell:
        if (shell('getprop','ro.product.manufacturer')!='samsung'
                or shell('svc','usb','getFunctions')!='accessory'
                or shell('getprop','sys.usb.state')!='accessory,adb'):
            raise Blocked('기존에 승인된 삼성폰의 액세서리 상태를 확인하세요.')
        if not quiet(shell('dumpsys','audio'),shell('dumpsys','usb')):
            raise Blocked('통화 및 재생을 마치고 잠금 해제 상태에서 다시 시도하세요.')
        if verify is not None:
            verify(first)
        if target(inventory(),port)!=first:
            raise Blocked('장치가 바뀌었습니다. USB 전환을 취소합니다.')
        if closing is not None and closing.is_set():
            raise Blocked('창 종료 중에는 USB 전환을 취소합니다.')
        # Current default only. No persistent change, port reset or MTP request.
        shell('svc','usb','setFunctions')
        wait(4)
    last=target(inventory(),port)
    if verify is not None:
        verify(last)
    if (last.vendor,last.product)!=NORMAL or mode()!='normal':
        raise Blocked('일반 모드로 돌아오지 않았습니다. 같은 포트에 케이블을 다시 연결하세요.')
    return 'returned'


def _restore(owner,closing):
    # The worker cannot outlive the desktop byte lock or share an enrolled phone.
    if not isinstance(owner,_Owner) or not owner.gate.acquire(blocking=False):
        raise Blocked('실폰 작업 중입니다. 잠시 후 다시 시도하세요.')
    try:
        owner.verify()
        if not __debug__ or (closing is not None and closing.is_set()):
            raise Blocked('USB 복구를 시작할 수 없습니다.')
        from gd13my_usb_pc import PyUsb,libusb_path
        backend=PyUsb(libusb_path())
        def mode():
            return call('powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','RemoteSigned',
                        '-File',str(Path(__file__).with_name('return_oasis56_phone.ps1')))
        device=approved102(backend.devices)
        return recover(backend.devices,mode,own_server,time.sleep,closing=closing,
                       port=device.port,verify=identity102)
    finally:
        owner.gate.release()


def run(*,closing=None):
    if not __debug__ or (closing is not None and closing.is_set()):
        raise Blocked('USB 복구를 시작할 수 없습니다.')
    with ownership(LOCK) as owner:
        owner.parked=True
        return _restore(owner,closing)


def for_standby(messages,closing,owner=None):
    """Worker for a single explicit click. No Tk or CE bus operations."""
    try:
        status=run(closing=closing) if owner is None else _restore(owner,closing)
        if status not in ('ready','returned'):
            raise ValueError('unexpected return state')
        note='일반 USB 확인  ·  폰 연결을 누르세요'
    except Blocked as exc:
        note=str(exc)
    except Exception:
        note='복구를 확인하지 못했습니다. 실폰 창과 케이블을 확인하세요.'
    messages.put(('relink94',note))


def main():
    if not __debug__ or sys.argv[1:]!=['--return-once']:
        raise SystemExit('OASIS90.cmd recover')
    try:
        result=run()
    except Blocked as exc:
        print(exc)
        return 2
    except Exception:
        print('복구를 확인하지 못했습니다. 실폰 창, USB 점유 및 케이블 상태를 확인하세요.')
        return 3
    print('일반 USB 모드입니다.' if result=='ready' else '삼성폰이 일반 USB 모드로 돌아왔습니다.')
    print('대기 창에서 폰 연결을 누르고 홈에서 Android Auto를 시작하세요.')
    return 0


if __name__=='__main__':
    sys.exit(main())
