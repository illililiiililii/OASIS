"""Real .061 user paths from PC install journals only, without any APP injection."""
import json
import sys
import os
from contextlib import ExitStack
from check87_live import Compare, config, v, ROM, PINS, ROOT, sha256, SimpleQueue, Event, fm_powerup, TIMER_HZ,station_commands
from check88_cycle import HOME, SEED, SEED_READY, PARTNERS, directory, lab, PREF, PINS as PROFILES
from gates46_resume import read_sectors, read_files, mount


def expected(kind):
    f=directory(kind)/'installed.json'
    assert lab.file_hash(f)==PROFILES[kind][1]
    return {p:bytes.fromhex(h) for p,h in json.loads(f.read_bytes()).items()}


def paths(kind,final):
    assert kind in PARTNERS and final in ('install-applied','install-cold','restore-applied','restore-cold')
    run=HOME/('base88c' if kind=='base' else 'enhanced88a')
    visit=json.loads((run/(final+'.json')).read_bytes())
    assert visit['kind']==kind and visit['seed']['pin']==SEED[1] and visit['ready']==SEED_READY[1]
    js=[SEED,SEED_READY]
    for step in ('install-applied','install-cold','restore-prepared','restore-applied','restore-cold'):
        js.append((run/step/'writes.bin',visit[step]['pin']))
        if step==final:
            return js


def run(kind,final,tag):
    if not __debug__ or kind not in PARTNERS or not tag.startswith('compare88') or not tag.isalnum():
        raise ValueError('fresh PC tag required')
    assert lab.disk_usage(lab.WORK).free>10<<30 and all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    restored=final.startswith('restore')
    with ExitStack() as stack:
        js=paths(kind,final)
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,js)
        with mount(image,parts,sectors,0) as fs:
            assert read_files(fs)==expected(PARTNERS[kind] if restored else kind)
        before=config(image,parts,sectors)
        assert len(before)==8118 and sha256(before).hexdigest()==PREF and before[1631]==18
        image.seek(0)
        lo=lab.DISK_START_LBA
        card=v.ReadOnlyHsMmc(image,first_lba=lo,writable_lbas=(lo,lo+lab.MEDIA.stat().st_size//512))
        card.initial_sectors.update(sectors)
        g=Compare(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.layout='stock' if restored else 'A009'
        g.trace_home=kind=='enhanced' and not restored
        g.wait_radio=g.trace_menu=restored
        if g.trace_home:
            g.commands=station_commands()
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        g.rear_camera.now=lambda:g.clock_ticks()/TIMER_HZ
        try:
            stop=g.run_window(1200)['stop']
            assert stop=='guest_stopped' and g.step==len(g.commands) and g.navigation_ready
            assert not g.shell and not any(g.last_events[i] for i in (4,5,7))
            assert config(image,parts,card.initial_sectors|card.overlay)==before
            result=dict(kind=kind,phase=final,last=js[-1][1],steps=g.step,settings=PREF,
                        screenshots={s.stem:lab.file_hash(s) for s in out.glob('*.png') if s.stem!='lcd'},
                        assisted_boot=False,physical=False)
            (out/'evidence.json').write_text(json.dumps(result,indent=2))
        finally:
            g.stock_renderer.close()


if __name__=='__main__':
    run(*sys.argv[1:])
