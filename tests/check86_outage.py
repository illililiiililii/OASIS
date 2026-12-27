"""Isolated .061 boot with in-memory APP read faults. No updater/USB or persistent disk."""
import json
import os
import sys
from contextlib import ExitStack
from hashlib import sha256
from queue import SimpleQueue
from threading import Event

from oasis86_stock import PANEL, Panel, fm_powerup, lab, ROM, PINS, v
from check86_faults import (FOLLOW_JOURNALS, FOLLOW_ROOT, STEPS, baseline, mount,
                            read_sectors, read_files, Partition, MANAGER, NAV, MARKER)

MODES={'control':None,'navigation':NAV,'manager':MANAGER,'all87':'all-executables'}


def source(stack,mode):
    journals=[(FOLLOW_ROOT/('cycle-A009/install-'+stage)/'writes.bin',pin)
              for stage,pin in zip(STEPS,FOLLOW_JOURNALS,strict=True)]
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,journals))
    image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                stack.enter_context(lab.STOCK.open('rb')))
    parts,data=read_sectors(image,journals)
    reference={p:bytes.fromhex(x['sha256']) for p,x in baseline()['a009_app'].items()}
    target=MODES[mode]
    if mode=='all87':
        targets={p for p in reference if p.endswith('.exe')}
        if len(targets)!=15 or not {NAV,MANAGER}.issubset(targets):
            raise ValueError('unexpected executable inventory')
    else:
        targets={target} if target else set()
    faults=set()
    with mount(image,parts,data,0) as fs:
        if read_files(fs)!=reference or len(reference)!=123 or fs.exists(MARKER):
            raise ValueError('expected the verified A009 PC trial after cold start')
        if targets:
            paths={p.casefold():p for p in fs.walk.files('/')}
            for path in targets:
                e=fs._get_dir_entry(paths[path])
                faults.add(parts[0]['lba'][0]+fs.fs.get_data_cluster_address(e.get_cluster())//512)
    if len(faults)!=len(targets):
        raise ValueError('shared or missing first sector')
    for lba in faults:
        buf=Partition(image,parts[0]['lba'],data).sector(lba)
        if len(buf)!=512 or not buf.startswith(b'MZ'):
            raise ValueError('invalid fixture')
        # One unreadable header per target. Never emit this seed or any disk image.
        data[lba]=bytes(512)
    if targets:
        with mount(image,parts,data,0) as fs:
            check=read_files(fs)
            if (set(check)!=set(reference) or {k for k in check if check[k]!=reference[k]}!=targets):
                raise ValueError('unexpected change set')
    image.seek(0)
    first=lab.DISK_START_LBA
    card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(data)
    return card


class Desktop(Panel):
    shell=False
    observe_start=True
    boot_only=True
    warning=False
    allow96=False
    step=0
    viewing=False
    index=0

    def consume(self,cmd):
        if not self.viewing or (self.step!=3 and not (self.shell and self.step==len(PANEL))):
            raise ValueError('unattended control only')
        command=super().consume(cmd)
        if command is None or command==['end']:
            return command
        # Stock shell UI only, one prompted button at a time. No file actions.
        choices=[('bar',25,479),('start',25,467),('programs',93,317),('explorer',190,348)]
        if self.index>=len(choices) or command!=[choices[self.index][0]]:
            raise ValueError('unexpected shell observation')
        _,x,y=choices[self.index]
        self.index+=1
        return ['tap',str(x),str(y)]

    def operator_input(self):
        # Only ordinary position/menu buttons. Never start an executable,
        # insert update media, use a panel sequence or accept PC input files.
        super().operator_input()
        t=self.clock_ticks()
        if self.shell or self.closing.is_set():
            self.closing.set()
            return
        if self.step==0 and t>=16800000:
            self.save('before-position')
            self.controls.put('position')
            self.step=1
            print('position',t,flush=True)
        elif self.step==1 and t>=20500000:
            self.save('before-menu')
            from view_gd13my import NAVIGATION_MENU_PACKET
            self.micom.request_display('navigation')
            self.submit_input(NAVIGATION_MENU_PACKET,t)
            self.step=2
            print('menu',t,flush=True)
        elif self.step==2 and t>=24500000:
            self.save('after-menu')
            self.step=3
            if self.viewing:
                if (self.consent or self.navigation_ready or
                        sha256((self.output.parent/'after-menu.png').read_bytes()).hexdigest()!=
                        '89368b459928b6087ff2e317909c69955df72fa083d25625a79ffb9f6b11bdde'):
                    raise ValueError('unexpected initial shell')
                print('desktop snapshot matched, waiting for local observation',flush=True)
            else:
                self.closing.set()


class WarningPanel(Desktop):
    """Check normal panel handling after one physical-style tap, even if NAVI never becomes ready."""
    warning=True
    panel_tick=19000000
    touched=False
    launched=False

    def operator_input(self):
        Panel.operator_input(self)
        t=self.clock_ticks()
        if not self.touched and t>=16800000:
            self.save('before-tap')
            if sha256((self.output.parent/'before-tap.png').read_bytes()).hexdigest()!=(
                    '193bf50444d0ed11df2e70f7866ba6665d00cbcd5d5c441315e8798b0675a61b'):
                raise ValueError('warning screen did not match')
            self.tap(399,393)
            self.touched=True
            self.boot_only=False
            print('consent tap',t,flush=True)
        if self.shell and not self.launched:
            self.save('after-panel')
            self.launched=True
        if (self.shell and not self.viewing) or (not self.shell and t>=26600000):
            self.closing.set()


def run(mode,tag,extra=None):
    if extra is not None and (mode,extra) not in (('manager','--desktop'),('navigation','--panel'),
                                                  ('navigation','--panel-desktop')):
        raise ValueError('no interactive control for this profile')
    if (not __debug__ or mode not in MODES or not tag.startswith('out87' if mode=='all87' else 'out86') or
            not tag.isascii() or not tag.isalnum() or lab.disk_usage(lab.WORK).free<10<<30):
        raise ValueError('PC trial conditions')
    if not all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK)):
        raise ValueError('ROM or clock mismatch')
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=lab.WORK/'astra62'/tag
    out.mkdir()
    with ExitStack() as stack:
        card=source(stack,mode)
        print('A009 memory-only boot',mode,flush=True)
        panel=extra in ('--panel','--panel-desktop')
        cls=WarningPanel if panel else Desktop
        g=cls(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.viewing=extra in ('--desktop','--panel-desktop')
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        try:
            stop=g.run_window(1100)['stop']
            u=bytes(g.uart.output).lower()
            result=dict(mode=mode,stop=stop,ticks=g.clock_ticks(),steps=g.step,shell_taps=g.index,
                        consent=bool(g.consent),navigation_ready=g.navigation_ready,
                        virtual_writes=len(card.overlay),installer=False,physical=False,
                        events={s.decode():u.count(s) for s in
                                (b'complete register process -- path_av',b'path_navi',
                                 b'app_agree_navi2cubis',b'onhardkey',b'can create explorer',
                                 b'install.exe',b'fault:',b'systemshutdown')},
                        screens={s.stem:sha256(s.read_bytes()).hexdigest() for s in out.glob('*.png')
                                 if s.stem in ('before-position','before-menu','after-menu','before-tap','after-panel')})
            print(json.dumps(result),flush=True)
            if (stop!='guest_stopped' or g.step!=(len(PANEL) if panel else 3)
                    or any(g.last_events[i] for i in (4,5,7)) or (not panel and g.shell)
                    or (g.viewing and g.index!=4)):
                raise ValueError('unconfirmed control')
            (out/'measure.json').write_text(json.dumps(result,indent=2))
        finally:
            g.stock_renderer.close()


if __name__=='__main__':
    run(*sys.argv[1:])
