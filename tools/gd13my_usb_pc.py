"""Back the .061 emulated MUSB port with a selected physical Android phone."""

from concurrent.futures import CancelledError, ThreadPoolExecutor, wait
import os
from pathlib import Path
import sys
from time import monotonic

from gd13my_musb import DEVCTL, DMA_INTR, INTRRX, INTRTX, INTRUSB, HostMusb, UsbTransferError, UsbTransferPending

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from i30_receiver.cli import libusb_path
from i30_receiver.protocol import VERSION_OPTIONS_MAX, version_response
from i30_receiver.wire import Message, ProtocolError
from i30_receiver.transport import (GD13MY_ACCESSORY_IDENTITY, Disconnected, Timeout, TransportError,
                                    request_aoa)
from i30_receiver.usb_pc import PyUsb


# Automatic selection never sends vendor requests to arbitrary USB hardware.
AUTO_PHONE_IDS = {(0x04e8, 0x6860)}
VERSION_REQUEST = bytes.fromhex('00030006000100010006')
VERSION_REPLY_SECONDS = 4
VERSION_RECOVERY_LIMIT = 2
VERSION_CABLE = 'Android Auto 버전 응답 없음 · 같은 USB 포트에 케이블을 다시 연결하세요'
AOA_REENUMERATE_SECONDS = 8
USB_DIAGNOSTICS = os.environ.get('I30_USB_DIAGNOSTICS') == '1'
STARTUP_BULK_OUT_TRACE_LIMIT = 24
# Bench only. Never request additional packets or synthesize a guest ACK.
READY_POLL = os.environ.get('OASIS_TRIAL_READY_POLL') == '1'


def _backend_code(error):
    return getattr(getattr(error, '__cause__', None), 'backend_error_code', None)


def _native_code(error):
    code = getattr(error, 'native_error', None)
    if code is None:
        code = getattr(getattr(error, '__cause__', None), 'win_error', None)
    return code


def _operation_name(error):
    return error.operation.replace(' ', '_') if error.operation else None


def _hex(value):
    return None if value is None else f'{value:#04x}'


def _count(value):
    try:
        return len(value)
    except TypeError:
        return None


class PhonePort:
    # These handles are unavailable for I/O or handoff until reader teardown ends.
    retiring_handles = None
    bulk_owner = None
    inventory_worker = None  # optional PC viewer, never used to attach a device

    def __init__(self, port, library, status, trace=None, *, wait_for_test=False):
        self.requested_port = port
        self.switch_requested = None
        self.switch_retry = None
        self.switch_deadline = None
        self.port = port
        try:
            self.backend = PyUsb(library or libusb_path())
        except TransportError as error:
            raise ValueError(str(error)) from error
        self.status = status
        self.trace = trace or status
        self.last_status = None
        self.device = self.raw = self.link = None
        self.config = 0
        self.version_input = None
        self.version_packet = None
        self.version_deadline = None
        self.version_retries = 0
        self.recovery_candidate = None
        self.control_packet_size = 64
        self.next_poll = float('inf') if wait_for_test else 0
        self.next_bulk_retry = 0
        self.bulk_reader = None
        self.bulk_input = None
        self.bulk_metrics = {}
        self.bulk_diag_deadline = monotonic() + 1.0
        self.controller = HostMusb(self, self.musb_session_changed if USB_DIAGNOSTICS else None)
        if wait_for_test:
            self.notify(f'물리 USB {self.port} · CE 시험 시작 대기')

    def notify(self, text):
        if text != self.last_status:
            self.status(text)
            self.last_status = text

    def musb_session_changed(self, **fields):
        self.diag('musb_session_changed', **fields)

    def diag(self, event, **fields):
        if not USB_DIAGNOSTICS:
            return
        trace = getattr(self, 'trace', None)
        if not callable(trace):
            return
        parts = [f'{key}={value}' for key, value in fields.items() if value is not None]
        suffix = f" {' '.join(parts)}" if parts else ''
        trace(f'USB_DIAG t={monotonic():.6f} {event}{suffix}')

    def record_bulk(self, direction, endpoint, requested, actual=None, error=None):
        if not USB_DIAGNOSTICS:
            return
        if not hasattr(self, 'bulk_metrics'):
            self.bulk_metrics = {}
            self.bulk_diag_deadline = monotonic() + 1.0
        key = direction, endpoint
        metrics = self.bulk_metrics.setdefault(key, {
            'requests': 0, 'requested_bytes': 0, 'completed': 0, 'actual_bytes': 0,
            'zero': 0, 'short': 0, 'errors': 0, 'timeouts': 0, 'operations': 0,
        })
        metrics['operations'] += 1
        metrics['requests'] += 1
        metrics['requested_bytes'] += requested
        if actual is not None:
            metrics['completed'] += 1
            metrics['actual_bytes'] += actual
            metrics['zero'] += actual == 0
            metrics['short'] += actual != requested
        read_timeout = direction == 'in' and isinstance(error, Timeout)
        if read_timeout:
            metrics['timeouts'] += 1
        elif error is not None:
            metrics['errors'] += 1
        startup_write = direction == 'out' and metrics['operations'] <= STARTUP_BULK_OUT_TRACE_LIMIT
        failed_write = direction == 'out' and actual is not None and actual != requested
        if metrics['operations'] == 1 or startup_write or failed_write or (error is not None and not read_timeout):
            self.diag('bulk_transfer', direction=direction, endpoint=_hex(endpoint),
                      transfer=metrics['operations'], requested=requested, completed=actual,
                      error=error,
                      native_error=_native_code(error) if error is not None else None)
        now = monotonic()
        if now >= self.bulk_diag_deadline:
            self.flush_bulk_diagnostics(now=now)

    def flush_bulk_diagnostics(self, *, now=None):
        now = monotonic() if now is None else now
        for (direction, endpoint), metrics in getattr(self, 'bulk_metrics', {}).items():
            if not any(metrics.get(field, 0) for field in ('requests', 'errors')):
                continue
            self.diag('bulk_summary', direction=direction, endpoint=_hex(endpoint),
                      **{key: value for key, value in metrics.items() if key != 'operations'})
            for field in ('requests', 'requested_bytes', 'completed', 'actual_bytes',
                          'zero', 'short', 'errors', 'timeouts'):
                metrics[field] = 0
        self.bulk_diag_deadline = now + 1.0

    def reset(self):
        self.config = 0
        self.version_input = self.version_packet = None
        self.version_deadline = None
        pending = self.bulk_input
        if pending is not None and not pending.cancel():
            wait((pending,))
        self.bulk_input = self.bulk_owner = None

    def close_device(self, *, keep_link=False):
        if self.inventory_worker is not None:
            self.inventory_worker.discard()
        if self.retiring_handles is None:
            self.retiring_handles = self.raw, self.link
        else:
            # An interrupted handoff no longer has a receiver waiting for it.
            keep_link = False
        raw, link = self.retiring_handles
        raw_address = getattr(raw, 'address', None)
        link_address = getattr(getattr(link, 'device', None), 'address', None)
        self.device = self.raw = self.link = None
        try:
            self.flush_bulk_diagnostics()
            if USB_DIAGNOSTICS and self.controller.connected:
                regs = self.controller.data
                self.diag('musb_detach', devctl=_hex(regs[DEVCTL]), dma_irq=_hex(regs[DMA_INTR]),
                          tx_irq=_hex(int.from_bytes(regs[INTRTX:INTRTX + 2], 'little')),
                          rx_irq=_hex(int.from_bytes(regs[INTRRX:INTRRX + 2], 'little')),
                          pending_reads=sorted(self.controller.pending_reads))
        finally:
            self.bulk_metrics = {}
            try:
                self.controller.set_cable(False)
            finally:
                self.reset()
                if self.bulk_reader is not None:
                    self.bulk_reader.shutdown(cancel_futures=True)
                    self.bulk_reader = None
                try:
                    if link is not None and not keep_link:
                        link.close()
                        self.retiring_handles = raw, None
                finally:
                    if raw is not None and (link is None or raw is not link.device):
                        self.backend.dispose(raw)
                        self.retiring_handles = None, self.retiring_handles[1]
                self.retiring_handles = None
        close_status = getattr(getattr(link, 'device', None), 'close_status', None)
        # An open link handed to the receiver has not been released here.
        # Non-WinUSB backends do not report these OS-specific results.
        if keep_link or not isinstance(close_status, dict):
            close_status = {}
        self.diag('handle_release', raw_address=raw_address, link_address=link_address,
                  interface=getattr(link, 'interface_number', None), link_retained=keep_link,
                  winusb_free=close_status.get('winusb_free'), winusb_error=close_status.get('winusb_error'),
                  file_close=close_status.get('file_close'), file_error=close_status.get('file_error'))

    def shutdown(self):
        self.next_poll = float('inf')
        try:
            self.close_device()
        except Exception as close_error:
            if self.retiring_handles is None:
                try:
                    self.release_shutdown_controls()
                except Exception as control_error:
                    close_error.add_note(str(control_error))
            raise
        self.release_shutdown_controls()
        self.trace(f'물리 USB {self.port} 세션 종료 · 읽기 작업 및 핸들 반환')

    def release_shutdown_controls(self):
        try:
            self.backend.retry_pending_control(self.port)
        except TransportError as error:
            raise OSError(f'물리 USB {self.port} · 제어 핸들 반환 실패 · {error}') from error
        finally:
            self.backend.inventory.clear()
            self.diag('inventory_cleared', control_handles=_count(getattr(self.backend, 'control_handles', {})))

    def reconnect(self):
        if self.device is not None and self.device.accessory:
            self.recovery_candidate = self.device
        self.close_device()
        self.port = self.requested_port
        self.switch_requested = None
        self.switch_retry = None
        self.switch_deadline = None
        self.next_poll = monotonic() + 0.75
        self.diag('reconnect_requested', port=self.port)
        self.notify(f'물리 USB {self.port} · 가상 포트 다시 연결 중')

    def recover_version(self):
        self.version_deadline = None
        if self.version_retries >= VERSION_RECOVERY_LIMIT:
            self.notify(VERSION_CABLE)
            return False
        self.version_retries += 1
        retry_port = self.device.port
        self.reconnect()
        # Automatic recovery belongs to the failed physical port, even when
        # discovery was automatic. Never reset a different connected phone.
        self.port = retry_port
        self.notify(f'Android Auto 버전 응답 없음 · USB 초기화 {self.version_retries}/{VERSION_RECOVERY_LIMIT}')
        self.diag('version_recovery', attempt=self.version_retries)
        return True

    def take_projection_link(self):
        """Give the already-open handle to the receiver once CE releases its pipes."""
        if self.link is None or self.version_packet is None:
            return None
        claimed = self.link, self.version_packet
        self.next_poll = float('inf')
        try:
            self.close_device(keep_link=True)
        except Exception as error:
            if self.retiring_handles is None:
                claimed[0].close()
            elif isinstance(error, (OSError, RuntimeError)):
                self.defer_reader_cleanup(error)
                return None
            raise
        return claimed

    def defer_reader_cleanup(self, error):
        self.next_poll = monotonic() + 0.25
        self.diag('reader_cleanup_deferred', error_type=type(error).__name__)

    def poll(self):
        now = monotonic()
        if self.retiring_handles is not None:
            if now < self.next_poll:
                return False
            try:
                self.close_device()
            except (OSError, RuntimeError) as error:
                if self.retiring_handles is None:
                    raise
                self.defer_reader_cleanup(error)
                return False
            now = monotonic()
        if self.version_deadline is not None and now >= self.version_deadline and self.recover_version():
            return True
        worker = self.inventory_worker
        pending = worker is not None and worker.pending
        if now < self.next_poll and not (pending and worker.ready()):
            if not self.controller.pending_reads:
                return False
            # A completed read is already owned by this port. Deliver on the
            # emulator thread, never from a future callback. Preserve backoff
            # on timeout, cancellation, disconnect and unissued work.
            if now >= self.next_bulk_retry or (
                    READY_POLL and self.bulk_input is not None and self.bulk_input.done()
                    and not self.bulk_input.cancelled() and self.bulk_input.exception() is None):
                self.next_bulk_retry = now + 0.005
                return self.controller.retry_bulk_reads()
            return False
        if not pending:
            self.next_poll = now + 0.25
        stage = '장치 열거'
        try:
            if pending:
                # A slow scan cannot be overtaken by a second one. At the
                # next deadline join it, even if the worker is still busy.
                devices = worker.finish()
            elif worker is not None and worker.start():
                return False
            else:
                devices = self.backend.devices()
            self.diag('inventory', count=_count(devices),
                      control_handles=_count(getattr(self.backend, 'control_handles', {})))
            if self.port == 'auto':
                matches = [item for item in devices if item.port and
                           not item.mass_storage and
                           (item.accessory or (item.vendor, item.product) in AUTO_PHONE_IDS)]
                if len(matches) > 1:
                    self.notify('호환 폰이 여러 대입니다. 실행 시 -UsbPort로 포트를 지정하세요.')
                    return False
            else:
                matches = [item for item in devices if item.port == self.port]
            candidate = matches[0] if len(matches) == 1 else None
            if self.device is not None and candidate != self.device:
                self.diag('device_lost', previous_address=getattr(self.device, 'address', None),
                          candidate_address=getattr(candidate, 'address', None))
                self.close_device()
                self.version_retries = 0
                self.recovery_candidate = None
                self.next_poll = now + 0.75
                self.notify('기기 분리 · USB 재열거 대기')
                return True
            if candidate is None:
                self.switch_requested = None
                self.switch_retry = None
                self.switch_deadline = None
                self.version_retries = 0
                self.recovery_candidate = None
                self.notify(f'물리 USB {self.port} 연결 대기')
                return False
            if candidate == self.device:
                return False
            previous = getattr(self, 'recovery_candidate', None)
            if previous is not None and previous != candidate:
                # Re-enumeration can finish between two polls with no empty
                # inventory. Discard the old address and its exhausted budget.
                self.recovery_candidate = None
                self.version_retries = 0
            if candidate == getattr(self, 'switch_requested', None):
                if self.switch_deadline is not None and now >= self.switch_deadline:
                    self.switch_deadline = None
                    self.notify(f'물리 USB {self.port} · AOA 재열거 시간 초과 · USB 다시 연결을 눌러 재시도')
                return False
            if candidate.mass_storage:
                self.notify(f'USB {self.port} · 지원 대상 외 기기')
                return False
            host_switch = not candidate.accessory and (candidate.vendor, candidate.product) not in AUTO_PHONE_IDS
            if host_switch and getattr(self, 'requested_port', self.port) == 'auto':
                self.notify('이 폰으로 AOA를 시작하려면 실행 시 -UsbPort로 포트를 지정하세요.')
                return False
            # Only before a new acquisition. Never run a desktop identity
            # lookup on the configured link's periodic inventory path.
            guard = getattr(self, 'before_open', None)
            if guard is not None:
                stage = '시험폰 재확인'
                guard(candidate)
            stage = '이전 USB 제어 핸들 반환'
            self.backend.retry_pending_control(candidate.port)
            label = f'{candidate.vendor:04x}:{candidate.product:04x}'
            stage = f'{label} 장치 열기 및 구성 조회'
            raw = self.backend.get_device(candidate)
            self.diag('device_opened', port=candidate.port, address=candidate.address,
                      vendor=f'{candidate.vendor:04x}', product=f'{candidate.product:04x}',
                      accessory=candidate.accessory)
            try:
                config = self.backend.active_configuration(raw)
                if raw.bDeviceClass == 9 or any(item.bInterfaceClass in (8, 9) for item in config):
                    raise TransportError('The selected USB device exposes storage or a hub interface')
                if raw.speed is not None and raw.speed > 3:
                    raise TransportError('The selected device requires a USB 2.0 link for this host model')
            except TransportError:
                self.backend.dispose(raw)
                raise
            packet_size = raw.bMaxPacketSize0
            if packet_size not in (8, 16, 32, 64):
                self.backend.dispose(raw)
                raise TransportError('Unsupported endpoint zero packet size')
            if host_switch:
                # The unmodified WinCE client only starts AOA for the legacy
                # Samsung ID. Switch an explicitly selected new phone here.
                stage = f'{label} 호스트 AOA 전환'
                self.switch_requested = candidate
                self.switch_deadline = None
                try:
                    protocol = request_aoa(self.backend, candidate, GD13MY_ACCESSORY_IDENTITY)
                except TransportError:
                    if self.switch_retry != candidate:
                        self.switch_retry = candidate
                        self.switch_requested = None
                        self.next_poll = monotonic() + 0.75
                    raise
                switched_at = monotonic()
                self.next_poll = switched_at + 0.75
                self.switch_deadline = switched_at + AOA_REENUMERATE_SECONDS
                self.diag('host_aoa_switch', port=candidate.port, protocol=protocol)
                self.notify(f'물리 USB {self.port} · AOA {protocol} USB 재열거 대기')
                return False
            # A newly enumerated accessory can still be waiting for WinUSB.
            # Keep the guest disconnected until the data interface is usable.
            if candidate.accessory:
                stage = f'{candidate.vendor:04x}:{candidate.product:04x} 액세서리 인터페이스'
                link = self.backend.open_accessory(candidate, raw=raw, release_libusb=True)
                if candidate == self.recovery_candidate:
                    self.recovery_candidate = None
                    try:
                        link.reset_bulk_endpoints()
                    except Disconnected:
                        link.close()
                        raise
                    except TransportError as error:
                        self.diag('accessory_reset_failed', error=str(error))
                    else:
                        self.diag('accessory_reset_ok', address=candidate.address)
                self.diag('accessory_claimed', address=candidate.address,
                          interface=getattr(link, 'interface_number', None),
                          config=getattr(link, 'configuration', None),
                          bulk_in=_hex(getattr(link, 'input_endpoint', None)),
                          bulk_out=_hex(getattr(link, 'output_endpoint', None)),
                          transport=getattr(link, 'transport', None))
            else:
                link = None
            self.device, self.raw, self.link = candidate, raw, link
            self.switch_requested = self.switch_retry = self.switch_deadline = None
            self.port = candidate.port
            self.active_config = config.bConfigurationValue
            self.control_packet_size = packet_size
            try:
                self.controller.set_cable(True, raw.speed == 3)
            except Exception:
                self.close_device()
                raise
            if USB_DIAGNOSTICS:
                regs = self.controller.data
                self.diag('musb_attach', address=candidate.address,
                          devctl=_hex(regs[DEVCTL]), usb_irq=_hex(regs[INTRUSB]))
            self.notify(f'물리 USB {self.port} · {candidate.vendor:04x}:{candidate.product:04x} 가상 포트 연결')
            return True
        except TransportError as error:
            code = _backend_code(error)
            detail = '\n'.join((str(error), *getattr(error, '__notes__', ())))
            self.diag('poll_error', stage=stage, error=detail,
                      backend_error_code=code, native_error=_native_code(error),
                      native_operation=_operation_name(error))
            hint = ''
            if code == -3:
                hint = ' · ADB 등 같은 장치를 사용 중인 프로그램을 확인하세요'
            elif sys.platform == 'win32' and code == -5 and stage.endswith('장치 열기 및 구성 조회'):
                hint = ' · AOA 요청 전입니다. Windows 장치 관리자에서 이 USB 기능의 WinUSB 바인딩을 확인하세요'
            self.notify(f'Windows USB 접근 실패 · {stage} · {error}{hint}')
            return False

    def exchange(self, label, function, *args, **kwargs):
        try:
            return self.backend.invoke(function, *args, **kwargs)
        except TransportError as error:
            self.transfer_failed(label, error)

    def transfer_failed(self, label, error, pending_on_timeout=False):
        if isinstance(error, Disconnected):
            self.close_device()
            self.version_retries = 0
            self.recovery_candidate = None
            self.next_poll = monotonic() + 0.75
            self.notify('물리 USB 재열거 대기')
        elif pending_on_timeout and isinstance(error, Timeout):
            raise UsbTransferPending from error
        else:
            self.notify(f'{label} 실패 · {error}')
        raise UsbTransferError(str(error)) from error

    def control(self, setup, data):
        kind, request, value, index, length = setup
        if self.raw is None or (not kind & 0x80 and len(data) != length):
            raise UsbTransferError('Invalid USB control payload')
        if (kind, request, index, length) == (0, 5, 0, 0) and value <= 127:
            self.trace(f'WinCE USB SET_ADDRESS {value}')
            return b''  # The guest USB address belongs to the emulated bus.
        if (kind, request, index, length) == (0x80, 8, 0, 1):
            return bytes((self.config,))
        if (kind, request, index, length) == (0, 9, 0, 0):
            if value not in (0, self.active_config):
                raise UsbTransferError('The requested configuration is not active on Windows')
            self.config = value
            self.trace(f'WinCE USB SET_CONFIGURATION {value}')
            return b''
        if kind == 0 and request == 3 and length == 0:
            # The direct WinUSB handle already selected the AOA data interface.
            # The guest bus still sends SET_INTERFACE; acknowledge it locally
            # instead of treating the phone's vendor-interface rejection as a
            # physical disconnect.
            self.trace(f'WinCE USB SET_INTERFACE alt={value} interface={index}')
            return b''
        try:
            label = f'USB 제어 요청 {kind:02x}/{request:02x}/{value:04x}/{index:04x}'
            if request in (51, 52, 53) or (kind == 0x80 and request == 6 and value >> 8 in (1, 2)):
                self.diag('control_request', address=getattr(self.raw, 'address', None),
                          kind=f'{kind:02x}', request=f'{request:02x}', value=f'{value:04x}',
                          index=f'{index:04x}', length=length)
            control_device = self.raw
            if self.link is not None and getattr(self.link, 'transport', None) == 'winusb-direct':
                control_device = self.link.device
            if hasattr(control_device, 'control_transfer'):
                result = self.exchange(label, control_device.control_transfer, kind, request,
                                       value, index, length,
                                       b'' if kind & 0x80 else data, timeout=750)
            else:
                result = self.exchange(label, self.raw.ctrl_transfer, kind, request, value, index,
                                       length if kind & 0x80 else data, timeout=750)
        except UsbTransferError as error:
            self.diag('control_failed', address=getattr(self.raw, 'address', None),
                      kind=f'{kind:02x}', request=f'{request:02x}',
                      backend_error_code=_backend_code(error), native_error=_native_code(error))
            if (kind, request, value, index, length) == (0x40, 53, 0, 0, 0) and self.device is None:
                self.trace('WinCE AOA START · USB 재열거 시작')
                return b''  # A phone can change modes before returning the control status.
            raise
        if kind & 0x80:
            data = bytes(result)
            if kind == 0x80 and request == 6 and value >> 8 in (1, 2):
                self.trace(f'WinCE USB GET_DESCRIPTOR {value >> 8} · {len(data)}바이트')
                self.diag('descriptor', address=getattr(self.raw, 'address', None),
                          type=value >> 8, length=len(data), hex=data.hex())
            if (kind, request, value, index, length) == (0xc0, 51, 0, 0, 2) and len(data) == 2:
                self.notify(f'WinCE에서 실폰 AOA {int.from_bytes(data, "little")} 응답 수신')
            return data
        if result != length:
            raise UsbTransferError('Short USB control write')
        if kind == 0x40 and request in (52, 53):
            self.trace(f'WinCE AOA 요청 {request} · 설정 번호 {index} · {length}바이트')
        return b''

    def accessory_link(self):
        if self.device is None or not self.config or not self.device.accessory:
            raise UsbTransferError('The guest has not configured the accessory interface')
        if self.link is None:
            self.diag('bulk_interface_open_begin', address=getattr(self.device, 'address', None),
                      raw_address=getattr(self.raw, 'address', None))
            try:
                # Polling replaces inventory objects. WinUSB can deny another handle to the same interface.
                self.link = self.backend.open_accessory(self.device, raw=self.raw)
                self.diag('bulk_interface_open_ok', address=getattr(self.device, 'address', None),
                          interface=getattr(self.link, 'interface_number', None),
                          bulk_in=_hex(getattr(self.link, 'input_endpoint', None)),
                          bulk_out=_hex(getattr(self.link, 'output_endpoint', None)),
                          transport=getattr(self.link, 'transport', None))
            except TransportError as error:
                self.diag('bulk_interface_open_failed', address=getattr(self.device, 'address', None),
                          backend_error_code=_backend_code(error), native_error=_native_code(error))
                self.notify(f'USB bulk 인터페이스 열기 실패 · {error}')
                raise UsbTransferError(str(error)) from error
        return self.link

    def write(self, address, data):
        link = self.accessory_link()
        if address != link.output_endpoint:
            raise UsbTransferError('Unknown accessory output endpoint')
        version_request = data == VERSION_REQUEST
        label = f'WinCE Android Auto 버전 요청 · 엔드포인트 {address:#04x}' if version_request else 'USB bulk 출력'
        if version_request:
            self.version_input = self.version_packet = None
            self.version_deadline = monotonic() + VERSION_REPLY_SECONDS
            self.diag('first_bulk_out_start', address=getattr(link.device, 'address', None),
                      endpoint=_hex(address), length=len(data),
                      interface=getattr(link, 'interface_number', None))
        try:
            written = self.backend.invoke(link.device.write, address, data, timeout=500)
            self.record_bulk('out', address, len(data), written)
            if version_request:
                self.diag('first_bulk_out_ok', address=getattr(link.device, 'address', None),
                          endpoint=_hex(address), written=written)
        except TransportError as error:
            self.record_bulk('out', address, len(data), error=error)
            if version_request:
                if error.operation == 'pipe timeout setup':
                    # The request never reached the device. A reply deadline
                    # here would trigger recovery for an OUT we did not issue.
                    self.version_deadline = None
                self.diag('first_bulk_out_failed', address=getattr(link.device, 'address', None),
                          endpoint=_hex(address), error=str(error),
                          backend_error_code=_backend_code(error), native_error=_native_code(error),
                          native_operation=_operation_name(error))
            if version_request and isinstance(error, Timeout):
                self.notify(f'{label} 실패 · {error}')
                raise UsbTransferError(str(error)) from error
            self.transfer_failed(label, error)
        if written != len(data):
            self.notify(f'{label} 실패 · {len(data)}바이트 중 {written}바이트만 전송됨')
            raise UsbTransferError('Short USB bulk write')
        if version_request:
            self.version_input = bytearray()
            self.trace(label)

    def read(self, address, size):
        link = self.accessory_link()
        if address != link.input_endpoint or not 0 < size <= 512:
            raise UsbTransferError('Unknown accessory input endpoint or packet size')
        data = self.read_bulk_packet(link, address, size)
        if self.version_input is not None:
            self.version_input.extend(data)
            buf = self.version_input
            if len(buf) < 4:
                return data
            expected = 4 + int.from_bytes(buf[2:4], 'big')
            if buf[:2] != b'\x00\x03' or not 12 <= expected <= 12 + VERSION_OPTIONS_MAX or len(buf) > expected:
                self.version_input = None
            elif len(buf) == expected:
                packet = bytes(buf)
                self.version_input = None
                try:
                    version_response(Message(0, 0, int.from_bytes(packet[4:6], 'big'), packet[6:]))
                except ProtocolError:
                    return data  # CE still receives and checks every byte.
                self.version_packet = packet
                self.version_deadline = None
                self.version_retries = 0
                self.diag('version_response', address=getattr(link.device, 'address', None),
                          endpoint=_hex(address), hex=packet[:12].hex(), size=len(packet))
                self.notify(f'WinCE에서 실폰 Android Auto 버전 응답 수신 · {packet[:12].hex()}')
        return data

    def read_bulk_packet(self, link, address, size):
        # Keep CE timers and IRQs running while WinUSB waits for the phone to send data.
        if self.bulk_input is None:
            if self.bulk_reader is None:
                self.bulk_reader = ThreadPoolExecutor(max_workers=1, thread_name_prefix='gd13my-usb-in')
            self.bulk_input = self.bulk_reader.submit(self.backend.invoke, link.device.read, address, size, timeout=15)
            self.bulk_owner = link, address, size
        # A NAK leaves a live host operation behind. Only its original pipe
        # can consume the result. Keep it drainable on an interrupted reset.
        owner = self.bulk_owner
        if owner is None or owner[0] is not link or owner[1] != address or owner[2] != size:
            raise UsbTransferError('Outstanding USB IN belongs to a different pipe or packet size')
        if not self.bulk_input.done():
            raise UsbTransferPending
        pending = self.bulk_input
        self.bulk_input = self.bulk_owner = None
        try:
            data = bytes(pending.result())
            if len(data) > size:
                error = UsbTransferError('USB IN completion exceeds requested packet size')
                self.record_bulk('in', address, size, error=error)
                raise error
            self.record_bulk('in', address, size, len(data))
            return data
        except CancelledError as error:
            self.record_bulk('in', address, size, error=error)
            raise UsbTransferError('Cancelled USB IN') from error
        except TransportError as error:
            self.record_bulk('in', address, size, error=error)
            self.transfer_failed('USB bulk 입력', error, pending_on_timeout=True)
