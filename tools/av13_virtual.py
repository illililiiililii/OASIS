"""Isolated integer PE A/B. Run from Repo with no concurrent guest, no USB."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import os
import shutil
import sys

from stage_ff10 import PINS, USB, OUT, WORK, pinned
from ce9_stage_probe import inventory, PyFatFS
import inspect_ce_pe
import verify_gd13my_virtual_phone as v
from av10_gate import IMAGE
from av13_clock import instrument
from av9_lcd import lcd_pixels, camera_number


class VirtualTiming(instrument(v.NativeIntegrationRun)):
    # NativeMenuVideoRun stops refreshing last_frame after the first AA frame.
    # Sample the active LCD itself without changing the guest surface.
    def publish_frame(self):
        super().publish_frame()
        if not self.active13 or len(self.frames13)>=2:
            return
        report,raw=self.display.capture_rgb(self.cpu.mem_read,self.contains_ram)
        if raw is None or (report['width'],report['height'])!=(800,480):
            return
        index=camera_number(lcd_pixels((800,480),raw))
        if index is not None and index not in self.frames13:
            self.frames13.add(index)
            self.log13('lcd',number=index)


ACTIVE_BUILDS = {
    'fallback15g': ('isolated-field-diagnostic-batch',
                    '31cf3722e8bf4d77711be386453aa798d8b7864fe11944c781fc2fddc9776167',
                    'bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'),
    'fallback15': ('isolated-field-diagnostic-batch',
                   '89ec230aec5a1a96c16d0cfefa8a68ed41bcfd1cc03cbd597de189b380d77843',
                   'bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'),
    'control14': ('isolated-field-diagnostic-batch',
                  '54c5dfc4eb6b2fb3e06d452dec84dd47f520b2a0190bd98abef796292d8ebbe6',
                  'bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'),
    'lower14': ('isolated-field-diagnostic-batch',
                '54c5dfc4eb6b2fb3e06d452dec84dd47f520b2a0190bd98abef796292d8ebbe6',
                '2339c2fd4934e36fdbd67f6b8e8eac262fd5ffff2451f1c665a4b774f8ee7626'),
    'pause14': ('isolated-field-diagnostic-batch',
                'b34539d9bef84bffe80f036d42ad5f160f54a752d912d4f6ab14717da0b795f9',
                'bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'),
    'recheck14': ('isolated-field-diagnostic-recheck-batch',
                  'db44ebc1ead2eb4f33b5353278090db865955ff9deae01c5a00a928bd97724d6',
                  'ca79d94e7015f1d5c7618ed9b5643a2823af54ad4cc2602f9492895c30f2c377'),
}


def main(mode, name):
    if (not __debug__ or mode not in ('h264bsd','planar','packed',*ACTIVE_BUILDS) or
            not name.isascii() or not name.isalnum()):
        raise ValueError('Expected a profile and a new alphanumeric run name')
    if shutil.disk_usage(WORK).free<10*1024**3:
        raise OSError('Space reserve')
    out=WORK/'accel10/av13'/name
    out.mkdir()
    build=OUT/('packed' if mode=='packed' else 'planar')/'isolated-field-diagnostic-batch'
    usb_pin,nav_pin=USB[build.parent.name],PINS['i30nav.dll']
    if mode in ACTIVE_BUILDS:
        suffix,usb_pin,nav_pin=ACTIVE_BUILDS[mode]
        build=OUT/mode/suffix
    sdk=Path('build/accel6-recheck').resolve()
    original=WORK/'accel10/retained-test-only.img'
    if sha256(original.read_bytes()).hexdigest()!=IMAGE:
        raise ValueError('Wrong bench base')
    evidence=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    inspect_ce_pe.ROM_EVIDENCE=evidence
    v.rom_exports=lambda: inspect_ce_pe.rom_exports(evidence)
    candidate=v.load_ce_candidate(build)
    if (sha256(candidate['i30usb.dll']).hexdigest()!=usb_pin or
            sha256(candidate['i30nav.dll']).hexdigest()!=nav_pin):
        raise ValueError('Wrong PE')
    pinned(sdk/'i30ddraw.dll')
    base=Path('D:/gd13my-h264-neon/build')
    with TemporaryDirectory(dir=out) as tmp:
        image=Path(tmp)/'probe.img'
        expected=inventory(original)
        shutil.copyfile(original,image)
        if mode!='h264bsd':
            path='/Application/NAVI/i30sf9.dll'
            with PyFatFS(str(image),offset=1048576,preserve_case=True) as fs:
                if fs.exists(path):
                    raise ValueError('Unexpected provider')
                fs.writebytes(path,pinned(WORK/'accel9-ce/probe3/i30sf9.dll'))
            expected[path.casefold()]=PINS['i30sf9.dll']
        if inventory(image)!=expected:
            raise ValueError('Unexpected trial image change')
        v.NativeIntegrationRun=VirtualTiming
        sys.argv=[sys.argv[0],'--image',str(image),'--manifest',str(base/'gd13my-final-recovery/publisher-manifest.json'),
            '--disk',str(base/'recovery/media/gd13my-media-v2.img'),
            '--rom',str(base.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'),
            '--compiler',os.environ['GD13MY_HOME_CC'],'--openssl','C:/Program Files/Git/usr/bin/openssl.exe',
            '--output',str(out),'--seconds','1850','--boot-clock-mhz','4.5','--usb-clock-mhz','16',
            '--native-menu',str(base/'gd13my-final-recovery/stock-GDdNavi.exe'),
            '--native-menu-touch','400','400','--stock-ui','--auto-preferences','off','--calibrate',
            '--host-filetime','--guest-rtc','--stream-frames','36','--gearhead-startup','request',
            '--gearhead-av','inactive','--audio-route','stock-bt-compat','--camera','--rear-camera-source',
            '--restore-map','--min-free-gib','8','--ce-build',str(build),'--ce-ddraw-provider',str(sdk),
            '--field-log','--acceleration','dsp' if mode in ('fallback15','fallback15g') else 'directdraw']
        return v.main()


if __name__=='__main__':
    if sys.argv[1:2] in (['fallback15'],['fallback15g']):
        from av15_dsp import instrument as trace_driver
        VirtualTiming=trace_driver(VirtualTiming)
    sys.exit(main(*sys.argv[1:]))
