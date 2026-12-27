"""Full .061 boots from the actual visit journal chain. No stitching, startup assistance, or physical I/O."""
from check86_preferences import (lab, ROOT, ExitStack, SimpleQueue, Event, v, ROM, PINS,
                                  Panel, fm_powerup, config, MENUS, sha256)
from check87_cycle import HOME, SEED, PREF, STEPS, baseline, read_files, read_sectors, mount
from emulate_gd13my import TIMER_HZ
import os
import sys
import json

ORIGINAL='cycle87a'
EXPERIMENTS={'enhanced':39,'map39':39,'station':40,'rejoin':41,'icon41':41,'icon42':42,
             'icon43':43,'map43':43,'map44':44}
INSTALL=['6686808730bc8459f99a56f721c28f6114cc99b96d8aab642342be8a129987ce',
         '07cf7b421f4148db667b6b4c03acaa881c3d2b238179201227762ff39f11cdc6',
         '61daf86cda9574440d430b39db07199e711d66c549e0c220476662bcf8d019f6']
RETURN=['27a2ce12bf0ae6264578f67fedcd204219a80b522f69defc5698da2e30178f33',
        '7a0a5901afa4fe805d53e09699baafb8c938e71ecfe1bfd0d8475a9a5aa7c2ab',
        'd46a229739150b8bf4ab47a03e79376da4eb9199cde5d24ed369c825be87bbde']


def chain(mode):
    if mode=='before':
        return [SEED]
    jobs=[('install',INSTALL)]
    if mode=='after':
        jobs.append(('restore',RETURN))
    elif mode!='installed' and mode not in EXPERIMENTS:
        raise ValueError('unknown profile')
    return [SEED]+[(HOME/ORIGINAL/(name+'-'+s)/'writes.bin',pin)
                   for name,pins in jobs for s,pin in zip(STEPS,pins,strict=True)]


def enhanced(image,parts,data,profile):
    """Change only the UI in a private FAT sector dictionary, never an installer."""
    from oasis47_phone import home_images, Partition, PyFatBytesIOFS
    import oasis63_ui
    apps,expected=home_images('claim56','--home63',True,True,map65=profile)
    assert len(apps)==3
    lba=parts[0]['lba']
    volume=Partition(image,lba,data,True)
    with PyFatBytesIOFS(volume) as fs:
        base=read_files(fs)
        layout=oasis63_ui.overlay(fs,volume)
        for name,blob in apps.items():
            assert sha256(fs.readbytes(name)).hexdigest()==expected[name][0]
            fs.remove(name)
            fs.writebytes(name,blob)
    with PyFatBytesIOFS(Partition(image,lba,data)) as fs:
        oasis63_ui.verify(fs,layout)
        updated=read_files(fs)
        assert updated.keys()==base.keys()
        for name,blob in apps.items():
            assert fs.readbytes(name)==blob
        sizes={p.lower():fs.getsize(p) for p in fs.walk.files()}
        changes={p:dict(before=base[p].hex(),after=v.hex(),size=sizes[p])
                 for p,v in updated.items() if v!=base[p]}
        assert {p.lower() for p in apps}<={p.lower() for p in changes}
        print(f'PC{profile} only',json.dumps(changes),flush=True)


def source(stack,mode):
    js=chain(mode)
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
    image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                stack.enter_context(lab.STOCK.open('rb')))
    parts,data=read_sectors(image,js)
    key='a009_app' if mode=='installed' or mode in EXPERIMENTS else 'stock_app'
    ref={p:bytes.fromhex(info['sha256']) for p,info in baseline()[key].items()}
    with mount(image,parts,data,0) as fs:
        if read_files(fs)!=ref or len(ref)!=(123 if key=='a009_app' else 119):
            raise ValueError('APP mismatch or marker')
    if mode in EXPERIMENTS:
        enhanced(image,parts,data,EXPERIMENTS[mode])
    raw=config(image,parts,data)
    if len(raw)!=8118 or sha256(raw).hexdigest()!=PREF or raw[1631]!=18:
        raise ValueError('preference mismatch')
    image.seek(0)
    lo=lab.DISK_START_LBA
    card=v.ReadOnlyHsMmc(image,first_lba=lo,writable_lbas=(lo,lo+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(data)
    return card,image,parts,raw


class Compare(Panel):
    wait_radio=False
    trace_menu=False
    prev_ack=None
    fixed_menu=False
    boot_only=True
    warning=False
    observe_start=True
    allow96=False
    ddi86=full86=True
    trace_home=False
    seen_home=(0,0,0)
    commands=((16800000,'consent','position'),(20000000,'map','rear'),
              (21000000,'camera','clear'),(21900000,'back','fm'),
              (22600000,'radio','menu'),(23400000,'menu','settings'),
              (24100000,'setting','page'),(24900000,'type2','end'))

    def operator_input(self):
        if self.closing.is_set():
            return
        if (self.output.parent/'input').exists():
            raise ValueError('scripted trial only')
        super().operator_input()
        if self.closing.is_set():
            return
        t=self.clock_ticks()
        if self.trace_home:
            current=tuple(self.uart.output.count(k) for k in
                          (b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME radio snapshot'))
            if current!=self.seen_home:
                print('home milestone',t,current,flush=True)
                self.seen_home=current
        target,name,action=self.commands[self.step]
        if t<target:
            return
        if self.trace_menu and name=='menu':
            from view_gd13my import NAVIGATION_MENU_ACK
            pins=tuple(self.uart.output.count(k) for k in (NAVIGATION_MENU_ACK,b'OnHardKey'))
            ack=(self.menu_button.is_set(),self.menu_sent is not None,len(self.micom.uart.input),*pins)
            if ack!=self.prev_ack:
                print('radio-menu pending/sent/rx/ack/hardkeys',t,*ack,flush=True)
                self.prev_ack=ack
            if not self.fixed_menu:
                self.save('fixed-menu')
                self.fixed_menu=True
            self.save('menu-sample')
            if lab.file_hash(self.output.parent/'menu-sample.png')!=MENUS[self.layout][1] or self.menu_sent is not None or pins[0]!=1:
                if t>=28000000:
                    (self.output.parent/'uart.bin').write_bytes(bytes(self.uart.output))
                    raise ValueError('no confirmed menu, no repeat, no touch')
                return
            self.commands=self.commands[:self.step]+tuple(
                (at+t-self.commands[self.step][0],n,op) for at,n,op in self.commands[self.step:])
        if self.wait_radio and name=='radio':
            # Separate user-order experiment, NOT the fixed-time regression.
            # Never send the next hardkey through an unfinished FM transition.
            self.save('sample')
            pin='b56ea6ae62c2d75af8bbcf702eef579e8bc7b1ca7f2ac23c74a9c1926b08add9'
            if lab.file_hash(self.output.parent/'sample.png')!=pin:
                if t>=24000000:
                    raise ValueError('FM did not appear, no key')
                if not (self.output.parent/'at-radio-deadline.png').exists():
                    self.save('at-radio-deadline')
                return
            self.commands=self.commands[:self.step]+tuple(
                (at+t-22600000,n,op) for at,n,op in self.commands[self.step:])
            print('visible FM before menu key',t,flush=True)
        self.save(name)
        print('visit',name,t,self.navigation_ready,flush=True)
        if not self.consent or (self.step and not self.navigation_ready):
            raise ValueError('not ready at fixed observation point')
        self.step+=1
        if action=='observe':
            return
        if isinstance(action,tuple):
            self.tap(*action)
        elif action=='position':
            self.controls.put('position')
        elif action in ('rear','clear','end'):
            self.capture(action)
            if action=='end':
                (self.output.parent/'uart.bin').write_bytes(bytes(self.uart.output))
                self.closing.set()
        elif action=='fm':
            for down in (True,False):
                self.micom.panel_source('radio',down)
        elif action=='menu':
            self.menu_button.set()
        elif action=='settings':
            x,digest=MENUS[self.layout]
            if lab.file_hash(self.output.parent/'menu.png')!=digest:
                raise ValueError('unverified menu, no touch')
            self.tap(int(x),135)
        elif action=='page':
            self.tap(720,438)
        else:
            raise ValueError('unknown comparison input')


def station_commands():
    # No reset, file actions or pairing. Use the verified .061 settings path.
    return (Compare.commands[:3]+
            ((21250000,'recover1','observe'),(21500000,'recover2','observe'),
             (21750000,'recover3','observe'))+Compare.commands[3:6]+
            ((24100000,'setting',(673,103)),(25000000,'other',(69,437)),
             (25500000,'other2',(69,437)),(26000000,'other3',(69,437)),
             (26500000,'other4',(602,247)),(27000000,'startup',(124,107)),
             (27500000,'start',(630,433)),(28000000,'connection',(630,244)),
             (28500000,'station',(630,433)),(29000000,'refresh',(630,370)),
             (29500000,'settings_link',(630,433)),(30000000,'connection2',(630,244)),
             (30500000,'station2','end')))


def run(mode,tag):
    trial=mode
    if trial in ('visible','confirm'):
        mode='after'
    if (not __debug__ or not tag.startswith('compare87') or not tag.isascii() or not tag.isalnum()
            or lab.disk_usage(lab.WORK).free<10<<30 or any(lab.file_hash(p)!=PINS[p] for p in (ROM,lab.CLOCK))):
        raise ValueError('invalid test environment')
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    with ExitStack() as stack:
        card,image,parts,before=source(stack,mode)
        g=Compare(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.wait_radio=trial in ('visible','confirm')
        g.trace_menu=trial=='confirm'
        g.layout='A009' if mode=='installed' or mode in EXPERIMENTS else 'stock'
        if mode in ('enhanced','map39'):
            g.commands=g.commands[:5]+((23400000,'menu','end'),)
        if mode=='map39':
            g.commands=g.commands[:1]+((19200000,'home',(170,430)),)+g.commands[1:]
        if mode=='rejoin':
            g.commands=station_commands()[:6]+((21900000,'back','observe'),(22400000,'later','observe'),(23800000,'resumed','end'))
        if mode in ('icon41','icon42','icon43','map43','map44'):
            g.commands=station_commands()[:6]+((21900000,'back','observe'),(22400000,'later','observe'),
                        (23800000,'resumed',(142,34)),(25000000,'tapped','end'))
            if mode in ('map43','map44'):
                g.commands=g.commands[:1]+((19200000,'home',(170,430)),)+g.commands[1:]
        if mode=='station':
            g.commands=station_commands()
        g.trace_home=mode in ('map39','map43','map44','station','rejoin','icon41','icon42','icon43')
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        g.rear_camera.now=lambda:g.clock_ticks()/TIMER_HZ
        try:
            stop=g.run_window(1200)['stop']
            if (stop!='guest_stopped' or g.step!=len(g.commands) or not g.navigation_ready or g.shell or
                    any(g.last_events[i] for i in (4,5,7))):
                raise ValueError('incomplete run')
            after=config(image,parts,card.initial_sectors|card.overlay)
            if after!=before:
                raise ValueError('preference changed')
            result=dict(mode=mode,steps=g.step,unchanged=after==before,sha256=PREF,order=trial,
                        screenshots={s.stem:lab.file_hash(s) for s in out.glob('*.png') if s.stem!='lcd'},
                        assisted_boot=False,physical=False)
            (out/'evidence.json').write_text(json.dumps(result,indent=2))
        finally:
            g.stock_renderer.close()


if __name__=='__main__':
    run(*sys.argv[1:])
