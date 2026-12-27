"""PC-only .061 boot compatibility of a real stock setting with existing app snapshots.

Each cold boot uses the same, separately captured DiskA3. No installation is simulated.
"""
from check86_outage import (os, sys, ExitStack, SimpleQueue, Event, Panel, lab, ROM, v,
                            fm_powerup, PINS, read_files, read_sectors, mount, baseline,
                            FOLLOW_JOURNALS, FOLLOW_ROOT, STEPS, sha256)
from gates46_audit import FOLLOW_RESTORE, DOC, HOME
import json

SEEDS={
    'stock86gate':'66ebdf11d7ed8444f580a79ecb0469bb2af82a7650994b6f70cf4b3fc316bb87',
    'stock86after':'de5b583dc2cc1fa6b80f757f3d1adc9c749de30e77ce5fbcadc93246eb588f7a',
    'stock86layer':'cb7421feecc16bada6ead48bcace67346f69fcca473d89172c7d102641a58c3a'}
ROOT=lab.WORK/'astra62'
CONFIG='/navi/bkuphcs'
MENUS={
    'A009':('400','5c5b8d53466ce4632d23c9f8fe2bbc4900a2eb611f9c3d6d0194a118f6620185'),
    'stock':('640','aeb6ce3f6c0420295371595adf338301dee80f404b0df2b262994c8a285a57a7')}


def sources():
    a=FOLLOW_ROOT/'cycle-A009'
    results={}
    for key,folder,name,pins in [
        ('A009',a,'install',FOLLOW_JOURNALS),
        ('return118',a,'restore',FOLLOW_RESTORE),
        ('return119',HOME/'return1','restore',
         [json.loads((DOC/'restore.json').read_bytes())['phases'][k]['journal'] for k in STEPS])]:
        results[key]=[(folder/(name+'-'+s)/'writes.bin',h) for s,h in zip(STEPS,pins,strict=True)]
    return results


def config(image,parts,sectors):
    with mount(image,parts,sectors,2) as fs:
        paths=[k for k in fs.walk.files('/') if k.casefold()==CONFIG]
        if len(paths)!=1:
            raise ValueError('stock preferences missing or ambiguous')
        return fs.readbytes(paths[0])


def source(stack,mode):
    pinned=sources()
    js=pinned['A009']+([] if mode=='A009' else pinned[mode])
    seed=ROOT/'stock86after/cow.bin'
    stack.enter_context(lab.read_share(seed))
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
    image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                stack.enter_context(lab.STOCK.open('rb')))
    parts,data=read_sectors(image,js)
    lo,hi=parts[0]['lba']
    app={n:r for n,r in data.items() if lo<=n<=hi}
    key='a009_app' if mode=='A009' else 'stock_app'
    ref={p:bytes.fromhex(info['sha256']) for p,info in baseline()[key].items()}
    with mount(image,parts,app,0) as fs:
        if read_files(fs)!=ref or len(ref)!=(123 if mode=='A009' else 119):
            raise ValueError('application mismatch')
    lo,hi=parts[2]['lba']
    _,saved=read_sectors(image,[(seed,SEEDS['stock86after'])])
    if len(saved)!=3067 or not all(lo<=n<=hi for n in saved):
        raise ValueError('expected only the Type 2 preference volume')
    raw=config(image,parts,saved)
    if len(raw)!=8118 or raw[1631]!=18:
        raise ValueError('unexpected input')
    image.seek(0)
    first=lab.DISK_START_LBA
    card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(app)
    card.initial_sectors.update(saved)
    return card,image,parts,raw


class Settings(Panel):
    boot_only=True
    warning=False
    observe_start=True
    allow96=False

    def consume(self,cmd):
        command=super().consume(cmd)
        x,pin=MENUS[self.layout]
        allowed=[['position'],['menu'],['tap',x,'135'],['tap','720','438'],['end']]
        if command is None or command==['end']:
            return command
        if self.step>=4 or command!=allowed[self.step]:
            raise ValueError('unexpected operation')
        self.save(('consent','map','menu','preference')[self.step])
        if self.step==2 and lab.file_hash(self.output.parent/'menu.png')!=pin:
            raise ValueError('unrecognized layout, no touch')
        self.step+=1
        return command


def run(mode,tag):
    if (not __debug__ or mode not in sources() or not tag.startswith('pref86')
            or not tag.isascii() or not tag.isalnum() or lab.disk_usage(lab.WORK).free<10<<30
            or not all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))):
        raise ValueError('PC trial conditions')
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    with ExitStack() as stack:
        card,image,parts,raw=source(stack,mode)
        g=Settings(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                   controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                   virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                   dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.layout='A009' if mode=='A009' else 'stock'
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        try:
            stop=g.run_window(1120)['stop']
            if (stop!='guest_stopped' or g.step!=4 or not g.navigation_ready or g.shell or
                    any(g.last_events[i] for i in (4,5,7))):
                raise ValueError('incomplete control')
            g.save('returned')
            after=config(image,parts,card.initial_sectors|card.overlay)
            result=dict(app=mode,ticks=g.clock_ticks(),steps=g.step,virtual_writes=len(card.overlay),
                        original=sha256(raw).hexdigest(),unchanged=after==raw,
                        screenshots={s.stem:lab.file_hash(s) for s in out.glob('*.png') if s.stem!='lcd'},
                        installer=False,physical=False)
            (out/'measure.json').write_text(json.dumps(result,indent=2))
            print(mode,result['unchanged'],flush=True)
        finally:
            g.stock_renderer.close()


if __name__=='__main__':
    run(*sys.argv[1:])
