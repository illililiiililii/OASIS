"""Virtual phone only. Assert reverse during an observed PE code sample, not the gesture gap."""
import sys
import pefile
from unicorn.arm_const import UC_ARM_REG_PC
from unicorn import UcError
from gd13my_arm import translate
from av14_timing import Timed, trial


class Active(Timed):
    armed14 = False
    match14 = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        path = trial.WORK/'accel9-ce/probe3/i30sf9.dll'
        trial.pinned(path)
        with pefile.PE(str(path)) as pe:
            section, = [s for s in pe.sections if s.Name.rstrip(bytes(1)) == b'.text']
            self.code14 = section.get_data()
            self.base14 = section.VirtualAddress

    def touches_valid(self, touches, first):
        valid = super().touches_valid(touches, first)
        if valid and self.stage == 'touch':
            if not self.armed14:
                phone = self.phone_port
                if phone.sent != 36 or phone.acks != 36 or phone.in_flight is not None:
                    raise ValueError('Unexpected gesture boundary')
                self.armed14 = True
                phone.frames += 4
            return False
        return valid

    def sample14(self, cpu):
        pc = cpu.reg_read(UC_ARM_REG_PC)
        if pc & 3 or pc & 4095 > 4064:
            return None
        mapping = translate(cpu, pc)
        if not mapping or mapping.physical is None:
            return None
        try:
            signature = bytes(cpu.mem_read(mapping.physical, 32))
        except UcError:
            return None
        offset = self.code14.find(signature)
        if offset < 0 or self.code14.find(signature, offset + 1) >= 0:
            return None
        rva = offset + self.base14
        base = pc - rva
        if base < 0 or base & 4095:
            return None
        # Match a distant, independent signature at the decoder_step export.
        site = translate(cpu, base + 0x11b8)
        if not site or site.physical is None:
            return None
        start = 0x11b8 - self.base14
        try:
            if bytes(cpu.mem_read(site.physical, 16)) != self.code14[start:start + 16]:
                return None
        except UcError:
            return None
        return rva

    def poll_devices(self, cpu):
        if self.armed14 and self.stage in ('touch','rearm14') and self.clock_units >= self.next_poll_units:
            phone = self.phone_port
            if phone.acks >= phone.frames:
                raise RuntimeError('No active provider match')
            if phone.in_flight is not None and phone.sent == phone.acks + 1:
                rva = self.sample14(cpu)
                if rva is not None:
                    self.match14 = rva
                    self.armed14 = False
                    self.camera_touch_suppressed = False
                    self.camera_focus_tick = self.camera_clear_tick = None
                    self.camera_resumed_tick = self.camera_projection_tick = None
                    self.camera_sent_tick = self.clock_ticks()
                    self.camera_capture_start = self.rear_camera.frames
                    self.micom.report_rear_view(True)
                    self.stage = 'camera'
        return super().poll_devices(cpu)

    def log13(self, kind, **extra):
        if kind == 'on':
            if self.match14 is None:
                raise RuntimeError('Unverified trigger')
            extra['provider_rva'] = hex(self.match14)
        super().log13(kind, **extra)


if __name__ == '__main__':
    trial.VirtualTiming = Active
    if sys.argv[1] not in trial.ACTIVE_BUILDS:
        raise ValueError('Require matched active build')
    sys.exit(trial.main(*sys.argv[1:]))
