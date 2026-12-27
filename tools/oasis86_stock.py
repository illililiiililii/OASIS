"""PC-only stock .061 panel and Explorer trial. No real USB, process launch or OEM payload."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
from queue import SimpleQueue
from threading import Event
import sys

import oasis54_home as home
from oasis54_home import lab, ROM, PINS, v
from verify_gd13my_oem_media import save_volatile_journal

ROOT = lab.WORK / 'astra86'
PANEL = ('position', 'menu', 'menu', 'destination', 'destination') * 2 + ('position',)


def stick(stack, target, profile):
    from gates43_guest import Scratch
    from oasis77_field import TARGET, check
    from gd13my_usb_32k import staged_usb_32k
    from stage_gd13my_media import host_files
    from shutil import copytree
    if profile not in ('Gate0', 'SW', 'AAC'):
        raise ValueError('only unmodified diagnostic media')
    tree=target/'USB'
    if profile=='AAC':
        from gates44_media import validate_pins
        pins=json.loads((Path(__file__).resolve().parents[1] /
                         'docs/research/gd13my-hardware-acceleration/oasis86/aac.json').read_bytes())['files']
        validate_pins(ROOT/'aac86a/USB',pins)
        copytree(ROOT/'aac86a/USB',tree)
        validate_pins(tree,pins)
    else:
        check(TARGET/profile/'USB',profile)
        copytree(TARGET/profile/'USB',tree)
        pins=check(tree,profile)['files']
    files={k:dict(bytes=p.stat().st_size,sha256=pins[k]) for k,p in host_files(tree).items()}
    (target/'manifest.json').write_text(json.dumps(dict(files=files)))
    carrier=stack.enter_context((lab.BUILD/'oem-full-execution/stock-usb.img').open('rb'))
    image,stats=staged_usb_32k(carrier,target,stack)
    print('virtual',profile,stats,flush=True)
    medium=Scratch(image)
    medium.folder=target
    if medium.controller.connected:
        raise ValueError('USB must start detached')
    return medium


class Panel(home.Home):
    step=0
    after=0
    last_events=()
    shell=False

    def operator_input(self):
        t=self.clock_ticks()
        u=bytes(self.uart.output).lower()
        markers=(b'onhardkey',b'exit to explor shell',b'can create explorer',b'systemshutdown',
                 b'exit to calibration shell',b'fault:',b'exception',b'install.exe',b'run touch_calib')
        events=tuple(u.count(p) for p in markers)
        if events!=self.last_events:
            print('events',t,dict((m.decode(),n) for m,n in zip(markers,events) if n),flush=True)
            self.last_events=events
        if events[4] or events[5] or events[7]:
            self.save('unexpected')
            self.closing.set()
            return
        if events[2]:
            self.shell=True
        cmd=self.output.parent/'input'
        if cmd.exists():
            parts=cmd.read_text('ascii').split()
            cmd.unlink()
            print('operator',t,parts,flush=True)
            if parts==['end']:
                self.closing.set()
            elif parts==['load96'] and self.shell and self.allow96 and self.medium.configuration:
                # Second PC CPU model only. Keep the guest deadline and CSV evidence unchanged.
                self.usb_clock_units=96000000
                self.use_usb_clock()
                self.allow96=False
                print('post-mount 96M units/s',t,self.clock_ticks(),flush=True)
            elif parts==['plug'] and self.shell and getattr(self,'medium',None) and not self.medium.controller.connected:
                self.medium.controller.set_cable(True, high_speed=True)
            elif parts==['unplug'] and getattr(self,'medium',None) and self.medium.controller.connected and self.medium.pending is None:
                self.medium.controller.set_cable(False)
            elif parts==['position']:
                self.controls.put('position')
            elif parts==['menu']:
                self.menu_button.set()
            elif parts==['radio']:
                for down in (True,False):
                    self.micom.panel_source('radio',down)
            elif len(parts)==3 and parts[0]=='tap':
                x,y=map(int,parts[1:])
                if 0<=x<800 and 0<=y<480:
                    self.tap(x,y)
            elif parts==['drag-options']:
                # Only move the off-centre Explorer dialog by its title bar.
                for x in range(692,206,-3):
                    self.pointer.put((x,151,True))
                self.pointer.put((208,151,False))
            else:
                raise ValueError('unexpected input')
            return
        ready=self.navigation_ready if not self.warning else (
            t>=8500000 and b'complete register process -- path_av' in u)
        if self.boot_only or not ready or self.step==len(PANEL):
            return
        if not self.after:
            self.after=t+600000
        if t<self.after or self.micom.uart.input or self.menu_button.is_set() or not self.controls.empty():
            return
        if self.step in (2,3,7,8) and self.menu_sent and not self.menu_slow:
            return
        self.save('before%02d'%self.step)
        key=PANEL[self.step]
        if key=='menu' and self.warning:
            # F2 in the windowed viewer waits for a NAVI acknowledgement.
            # A physical panel has no such dependency. Use its ordinary UART path.
            from view_gd13my import NAVIGATION_MENU_PACKET
            self.micom.request_display('navigation')
            self.submit_input(NAVIGATION_MENU_PACKET,t)
        elif key=='menu':
            self.menu_button.set()
        else:
            self.controls.put(key)
        print('panel',t,self.step,key,flush=True)
        self.step+=1
        self.after=t+50000

    def publish_frame(self):
        super().publish_frame()
        if not self.consent:
            self.save('lcd')


def run(tag, profile, assist, cold=None, warning=False, load96=False):
    if not __debug__ or not tag.isascii() or not tag.isalnum() or not tag.startswith('stock86'):
        raise ValueError('fresh local tag required')
    if load96 and (profile!='Gate0' or cold or warning):
        raise ValueError('load comparison restricted to Gate0')
    if lab.disk_usage(lab.WORK).free<10<<30 or not all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK)):
        raise ValueError('ROM, clock or space')
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=lab.WORK/'astra62'/tag
    out.mkdir()
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,()))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),stack.enter_context(lab.STOCK.open('rb')))
        first=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
        if cold:
            if not cold.isascii() or not cold.isalnum() or not cold.startswith('stock86') or profile!='none':
                raise ValueError('cold boot must be separate and unplugged')
            source=out.parent/cold/'cow.bin'
            raw=source.read_bytes()
            if len(raw)%516 or len(raw)>4<<20 or not raw:
                raise ValueError('unexpected stock journal')
            for n in range(0,len(raw),516):
                lba=int.from_bytes(raw[n:n+4],'little')
                if not first<=lba<card.sectors or lba in card.initial_sectors:
                    raise ValueError('invalid journal')
                card.initial_sectors[lba]=raw[n+4:n+516]
        usb=None if profile=='none' else stick(stack,out,profile)
        print('mode',assist,profile,cold,warning,flush=True)
        g=Panel(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                controls=SimpleQueue(),musb=usb.controller if usb else None,
                auto_calibrate=True,display_mode=2,virtual_bluetooth=True,virtual_camera=True,
                virtual_radio=True,virtual_dmb=True,dmb_connected=False,
                assist_navi_start=assist,assist_touch_calibration=assist)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        if usb:
            g.medium=usb
        g.warning=warning
        g.allow96=load96
        g.boot_only=bool(cold)
        try:
            result=g.run_window(5100 if load96 else 1500)
            print('stop',result['stop'],g.step,g.shell,g.stages,flush=True)
            if result['stop']!='guest_stopped' or not g.last_events or any(g.last_events[i] for i in (4,5,7)):
                raise RuntimeError('unexpected guest stop')
            save_volatile_journal(out/'cow.bin',card.initial_sectors | card.overlay)
            if usb:
                save_volatile_journal(out/'usb.bin',usb.overlay)
                print('SCSI',dict(usb.commands),len(usb.overlay),'pending',usb.pending is not None)
        finally:
            g.stock_renderer.close()


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag')
    p.add_argument('--profile',choices=['Gate0','SW','AAC','none'],default='none')
    p.add_argument('--assist',action='store_true',help='original PC NAVI start and touch helpers')
    p.add_argument('--cold',help='earlier stock86 virtual journal, no USB or panel sequence')
    p.add_argument('--warning',action='store_true',help='panel test before the virtual NAVI ready event')
    p.add_argument('--load96',action='store_true',help='allow a second USB CPU model before starting the Gate0 hash scan')
    a=p.parse_args()
    run(a.tag,a.profile,a.assist,a.cold,a.warning,a.load96)
