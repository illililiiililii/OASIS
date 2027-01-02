"""Private cold boots with fixed R input. Record read latency vs guest time and stock draw calls."""
from contextlib import ExitStack
from time import perf_counter_ns, process_time_ns
from hashlib import sha256
from collections import Counter
import sys
import json
import os
from check88_live import (Capture88, PINS, ROOT, ROM, v, Event, SimpleQueue, fm_powerup, TIMER_HZ,
    expected, paths, SEED, lab, config, PREF, read_files, read_sectors, mount, HOME)
from check89_layout import relocate, describe, runs, DATA
from check85_front import stock85
from gates46_resume import stock
from oasis80_producer import SITES, INNER, Producer, UC_HOOK_CODE
from observe_ce_dispatch import owner_token
from unicorn.arm_const import UC_ARM_REG_LR


A011_SCENARIOS=(('R1','a011-'),)+tuple((f'R{i}',f'a011r{i}-') for i in range(2,15))
A011_PREFIXES=tuple(prefix for _,prefix in A011_SCENARIOS)+('a011r15-','a011r16-','a011r17-')
A011_ENHANCED=frozenset(prefix+'enhanced' for prefix in A011_PREFIXES)|{'a011r14-enhanced-reinstall'}


def chain(profile):
    if profile.startswith(A011_PREFIXES):
        from check_a011_camera import installed
        return installed(profile)
    if profile=='delta89first':
        from check89_minimal import RUN,APPLIED,AFTER,MANIFEST
        from check89_cycle import installed_delta89
        path=RUN/'install-applied.json'
        assert path.resolve()==path and lab.file_hash(path)==APPLIED
        proof=json.loads(path.read_bytes())
        assert proof['manifest']==MANIFEST and proof['expected']==AFTER and proof['physical'] is False
        assert proof['seed']['pin']==SEED[1]
        return [SEED]+[(RUN/k/'writes.bin',proof[k]['pin'])
                       for k in ('install-prepared','install-applied')],installed_delta89()
    from check89_cycle import SELECTIVE
    if profile.removeprefix('normal') in SELECTIVE:
        from check89_cycle import factory89,installed_factory89
        returned=profile.startswith('normal')
        enhanced=SELECTIVE[profile.removeprefix('normal')]
        js,_=factory89('restore-cold' if returned else 'install-cold',enhanced=enhanced)
        return js,stock() if returned else installed_factory89(enhanced=enhanced)
    if profile in ('delta89','normaldelta89'):
        from check89_cycle import delta89,installed_delta89
        returned=profile=='normaldelta89'
        js,_=delta89('restore-cold' if returned else 'install-cold')
        return js,stock() if returned else installed_delta89()
    if profile in ('rear89','normalrear89'):
        from check89_cycle import rear89,installed89
        returned=profile=='normalrear89'
        js,_=rear89('restore-cold' if returned else 'install-cold')
        return js,stock() if returned else installed89()
    if profile=='rollback102':
        from check102_return import snapshot
        return snapshot()
    if profile in ('normalbase','normalenhanced'):
        from check89_cycle import source
        js,_=source(profile[6:])
        return js,stock()
    if profile=='stock':
        return [SEED],stock()
    if profile in ('base','enhanced'):
        return paths(profile,'install-cold'),expected(profile)
    if profile in ('visit','visitb'):
        return paths('enhanced' if profile=='visit' else 'base','branch-cold'),stock()
    raise ValueError('unreviewed profile')


class Reads89(v.ReadOnlyHsMmc):
    guest=None
    def command(self,op,arg,flags):
        if op not in (17,18) or self.guest is None:
            return super().command(op,arg,flags)
        t=self.guest.clock_ticks()
        start=perf_counter_ns()
        result=super().command(op,arg,flags)
        cost=perf_counter_ns()-start
        count=len(self.payload)//512
        rb=sum(max(0,min(b,arg+count)-max(a,arg)) for a,b in self.rb)
        if len(self.reads)>=100000:
            raise ValueError('unbounded read log')
        self.reads.append((t,arg,count,rb,cost))
        return result


class Origin89(Capture88):
    owner80=stack80=None
    sample80=0
    layers80=True
    sites80=SITES|INNER
    def bind(self,trace):
        self.writes=[]
        self.runs=Counter()
        if trace:
            for pc in self.sites80:
                self.cpu.hook_add(UC_HOOK_CODE,self.observe,begin=pc,end=pc)
        self.marked=False
        self.full89=sha256(stock85()).hexdigest()
        self.complete89=set()
        self.profiling=trace
        self.wall89=perf_counter_ns()
        self.cpu89=process_time_ns()

    def observe(self,c,pc,size,ctx):
        n=self.sample80
        Producer.observe80(self,c,pc,size,ctx)
        if pc==0x78d38 and self.sample80!=n and hasattr(self,'dispatch89'):
            self.dispatch89.fill(c)

    def log79(self,kind,**data):
        self.writes.append(dict(kind=kind,tick=self.clock_ticks(),thread=owner_token(self.cpu),
                                frame=self.rear_camera.frames,**data))

    def service_block(self,cpu,address,size,data):
        if getattr(self,'profiling',False) and getattr(self,'reverse64',False) and not self.complete89:
            self.runs[(owner_token(cpu),hex(address),hex(cpu.reg_read(UC_ARM_REG_LR)))]+=1
        super().service_block(cpu,address,size,data)

    def sample_panel(self,edge):
        if not getattr(self,'panel_trace',False):
            return
        # Raw byte snapshot only. No MMIO read callbacks or emulated latch.
        from gd13my_display import DISPC
        regs=self.display.data
        fields=[int.from_bytes(regs[DISPC+i:DISPC+i+4],'little')
                for i in (0x40,0x5c,0x64,0x68,0x70,0x7c,0x18,0x1c,0x80,0xac)]
        if (not self.panel89 or fields!=self.panel89[-1]['registers']
                or self.panel89[-1]['edge']!=edge):
            self.panel89.append(dict(tick=self.clock_ticks(),edge=edge,registers=fields))

    def capture(self,op):
        self.sample_panel(op)
        if getattr(self,'cost',None):
            self.cost.mark(op)
        super().capture(op)
        self.log79('operator',action=op,elapsed_ns=perf_counter_ns()-self.wall89,
                   cpu_ns=process_time_ns()-self.cpu89)
        if op!='rear':
            return
        # Extend the observation window only. Do not extend the first-eight safety gate.
        obs=self.rear_camera.frame_observer
        obs.trace_frames=384
        obs.budget=768
        obs.minimum_pairs=384
        record=obs.run.record
        def witness(kind,**fields):
            record(kind,**fields)
            if kind=='camera75':self.sample_panel('camera')
            if (fields.get('primary565')==self.full89 and fields['number']==fields['expected']
                    and fields['edge']=='w1c'):
                self.complete89.add(fields['number'])
            if fields['seq']>=64 and len(self.complete89)>=2 and fields['edge']=='w1c':
                self.rear_camera.frame_observer=None
        obs.run.record=witness


def run(profile,mode,at,trace,tag,panel='none',*,replay=False):
    if profile.startswith(A011_PREFIXES):
        from check89_sync import A011_MATCH,EARLY13,RAM_TAIL14,COW94
        if (not replay or trace!='trace' or not tag.startswith('compare89sync') or
                (A011_MATCH|EARLY13|RAM_TAIL14|COW94).get(tag.removeprefix('compare89sync'))!=(profile,mode,at,panel)):
            raise ValueError('only matched A011 runs from installed or restored journals')
    if profile=='rollback102':
        from check102_return import KEY
        if not replay or (mode,at,trace,panel,tag)!=('original','26','trace','path','compare89sync'+KEY):
            raise ValueError('isolated second rollback at the matched contact only')
    machine=Origin89
    tail_preview=tag=='compare89syncTail'
    strict=tag in ('compare89syncPublish','compare89syncPublishFast','compare89syncTail',
                   'compare89syncRepeatFast','compare89syncCacheOnly','compare89syncRepeatPlain')
    cadence=strict or tag in ('compare89syncCadence','compare89syncCadenceFast')
    fast_preview=tail_preview or tag in ('compare89syncCadenceFast','compare89syncPublishFast',
                                         'compare89syncRepeatFast','compare89syncCacheOnly')
    fast_cells=fast_preview and tag!='compare89syncCacheOnly'
    serial=cadence or tag in ('compare89syncSerial','compare89syncSerialCells')
    if serial and (not replay or (profile,mode,at,trace,panel)!=('enhanced','boot','20','trace','path')):
        raise ValueError('separate disconnected serial pair only')
    if replay:
        if not (trace=='trace' and panel in ('gc','path') and tag.startswith('compare89sync')):
            raise ValueError('separate fixed-input controls only')
        from check89_inputs import Inputs,Replay,SerialInputs,CadenceInputs
        mixin=CadenceInputs if cadence else SerialInputs if serial else Inputs
        class Scripted(mixin,Origin89):
            pass
        machine=Scripted
    if panel not in ('none','panel','gc','path'):raise ValueError('invalid sampler')
    if (not __debug__ or mode not in ('original','linear','cuts','shift89','early89','hot','basic','compact','front','boot','media95','restore90','tail14') or trace not in ('plain','trace','native','meter','fast')
        or at not in ('20','26') or not tag.startswith('compare89') or not tag.isalnum()):
        raise ValueError('invalid PC experiment')
    normal90=(mode=='restore90' and replay and panel=='path' and at=='20' and
              (profile,tag) in (('normalselect89','compare89syncRestore90'),
                                ('normalfirst89','compare89syncFirstRestore90')))
    media95=(mode=='media95' and replay and
             (tag,at) in (('compare89syncDesktop95Media26','26'),('compare89syncDesktop95Media20','20'),
                           ('compare89syncMatched96A010Media26','26')) and
             (profile,trace,panel)==('enhanced','trace','path'))
    linear97=(replay and (profile,mode,at,trace,panel,tag)==
              ('normalenhanced','linear','26','trace','path','compare89syncMatched97A010UndoLinear26'))
    tail14=(replay and (profile,mode,at,trace,panel,tag)==
            ('a011r14-enhanced-repeat-undo','tail14','26','trace','path','compare89syncMatchedR14RollbackTail26'))
    assert tail14 or linear97 or normal90 or media95 or mode=='original' or (profile=='visit' and mode in ('linear','cuts','shift89','early89')) or (profile,mode) in (('enhanced','hot'),('enhanced','compact'),('enhanced','front'),('enhanced','boot'),('base','basic'))
    assert lab.disk_usage(lab.WORK).free>10<<30 and all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    out=ROOT/tag
    out.mkdir()
    js,app=chain(profile)
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,js)
        proof=None
        paint_tag=tag.removeprefix('compare89sync')
        from check89_sync import PAINT,STATUS93
        if paint_tag in PAINT:
            when,direct=PAINT[paint_tag]
            if not replay or profile!='select89' or mode!='original' or panel!='path' or at!=when:
                raise ValueError('matched CE profiles only')
            from check89_paint import trial
            sectors,proof,app=trial(image,parts,sectors,app,direct)
        elif mode in ('hot','compact','front','boot','media95'):
            from check89_layout import hot
            sectors,proof,app=hot(image,parts,sectors,app,mode=mode)
        elif mode=='basic':
            from check89_basic import overlay
            sectors,proof,app=overlay(image,parts,sectors,app)
        elif mode!='original':
            sectors,proof=relocate(image,parts,sectors,mode,app)
            if linear97:
                from check97_rollback_layout import expected_layout
                assert json.loads(json.dumps(proof))==expected_layout()
        if paint_tag=='Ram94Persist26':
            from check_oasis94_cow import overlay
            assert replay and profile=='a011r15-enhanced' and proof is None
            proof,app=overlay(image,parts,sectors,app)
        if paint_tag in STATUS93:
            if not replay or (profile,mode,at,panel)!=STATUS93[paint_tag]:
                raise ValueError('isolated PC52 camera comparison only')
            from check93_cam93 import overlay
            proof,app=overlay(image,parts,sectors,app,mode,proof)
        with mount(image,parts,sectors,0) as fs:
            assert read_files(fs)==app
            rb=runs(describe(fs,compact=profile=='slim89')[0])
            if panel in ('gc','path'):
                from oasis88_package import TARGET
                active=TARGET
                if profile in ('a011r15-enhanced','a011r16-enhanced','a011r17-enhanced'):
                    from check_oasis93_side import SIDE,MEDIA
                    assert rb==[(14812,152767)] and app[SIDE].hex()==MEDIA
                    active=SIDE
                name,=[p for p in fs.walk.files() if p.casefold()==active]
                watched=fs.readbytes(name)
                if active!=TARGET:
                    assert sha256(watched).hexdigest()==MEDIA and len(watched)==17150657
                    chain93=list(fs.fs.get_cluster_chain(fs._get_dir_entry(name).get_cluster()))
                    assert len(chain93)==len(set(chain93))==33498
                    assert not any(14812<=c<14812+152767 for c in chain93)
                    rb=runs(chain93)
        before=config(image,parts,sectors)
        assert sha256(before).hexdigest()==PREF and before[1631]==18 and len(before)==8118
        image.seek(0)
        lo=lab.DISK_START_LBA
        card=Reads89(image,first_lba=lo,writable_lbas=(lo,lo+lab.MEDIA.stat().st_size//512))
        card.initial_sectors.update(sectors)
        head=parts[0]['lba'][0]+DATA-2
        card.rb=[(head+c,head+c+n) for c,n in rb]
        card.reads=[]
        g=machine(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        try:
            if replay:
                from check89_sync import contact
                g.early=Replay(contact(tag.removeprefix('compare89sync')))
                if tag=='compare89syncGrouped':
                    from oasis89_snap import Snapshots
                    g.guest_exceptions.snapshots=Snapshots(g.cpu)
                if fast_cells or tag in ('compare89syncTables','compare89syncRegisters','compare89syncSerialCells'):
                    from oasis89_cp import address_registers
                    stack.enter_context(address_registers(g.cpu))
                if fast_cells or tag in ('compare89syncScalars','compare89syncRegisters','compare89syncSerialCells'):
                    from oasis89_cp import scalar_registers
                    stack.enter_context(scalar_registers(g.cpu))
                if fast_cells or tag in ('compare89syncWrites','compare89syncRegisters','compare89syncSerialCells'):
                    from oasis89_cp import scalar_writes
                    stack.enter_context(scalar_writes(g.cpu))
            g.panel_trace=panel=='panel'
            g.panel89=[]
            if panel in ('gc','path'):
                from check89_gcwatch import Observer
                g.gc89=Observer(g,watched)
            if panel=='path':
                from check89_path import Dispatch
                if trace!='trace':raise ValueError('require CPU observations')
                g.dispatch89=Dispatch(g,app,profile)
            if replay and profile in ('select89','first89'):
                from check89_dc import Paint
                g.paint89=Paint(g,app)
            g.layout='A009' if profile in A011_ENHANCED or profile in ('base','enhanced','rear89','select89','first89','slim89') else 'stock'
            g.trace_home=profile in A011_ENHANCED or profile in ('enhanced','rear89','select89','first89','slim89')
            g.wait_for_navigation=True
            t=int(at)*1000000
            g.commands=(g.commands[0],(t,'map','rear'),(t+1000000,'camera','clear'),
                        (t+2000000,'after','observe'),(t+3500000,'back','end'))
            g.observe_release=True
            fm_powerup(g.micom)
            g.rear_camera.now=lambda:g.clock_ticks()/TIMER_HZ
            if trace in ('native','fast'):
                from oasis89_rgb import Native89
                g.display._native89=Native89()
            if cadence:g.preview_rows=[]
            if strict:
                g.strict_publication89=True
                g.replace_retries89=0
            if trace=='fast' or fast_preview:
                from oasis89_preview import Preview,TailPreview
                g.preview89=TailPreview() if tail_preview else Preview()
            g.bind(trace in ('trace','native','meter','fast'))
            if trace in ('meter','fast'):
                from oasis89_cost import Cost89
                g.cost=Cost89(g,stack)
            card.guest=g
            meta=dict(profile=profile,mode=mode,at=t,trace=trace,pins=[h for p,h in js],
                      runs=rb,files=len(app),layout_proof=proof,preference=PREF,physical=False)
            if replay:meta['operator89']='device-poll'
            if serial:meta['serial_ticks']=32768
            if cadence:meta['preview_ticks']=g.preview_ticks
            if strict:meta['strict_publication']=True
            if fast_preview:meta['preview_cache']=True
            if tail_preview:meta['uart_suffix']=True
            if tag=='compare89syncGrouped':meta['exception_groups']=[3,5]
            if fast_cells or tag in ('compare89syncTables','compare89syncRegisters','compare89syncSerialCells'):meta['cp15_cells']=True
            if fast_cells or tag in ('compare89syncScalars','compare89syncRegisters','compare89syncSerialCells'):meta['scalar_cells']=True
            if fast_cells or tag in ('compare89syncWrites','compare89syncRegisters','compare89syncSerialCells'):meta['write_cell']=True
            if panel=='path':meta['dispatcher']=app['/application/av/gddmedia.exe'].hex()
            (out/'input89.json').write_text(json.dumps(meta,indent=2))
            print('starting',profile,mode,at,trace,len(rb),flush=True)
            stop=g.run_window(1500)['stop']
            assert stop=='guest_stopped' and g.step==len(g.commands) and g.navigation_ready
            assert not g.shell and not any(g.last_events[i] for i in (4,5,7))
            assert config(image,parts,card.initial_sectors|card.overlay)==before
            assert not card.first_backing_error and card.reads
            result=dict(navi_ready_at_R=not g.late,end=g.clock_ticks(),cpu_ns=process_time_ns()-g.cpu89,
                        wall_ns=perf_counter_ns()-g.wall89,reads=len(card.reads),
                        screenshots={s.stem:lab.file_hash(s) for s in out.glob('*.png') if s.stem!='lcd'})
            if replay:result['operator89']=g.early.verify(g)
            if serial:result['serial89']=g.serial_proof()
            if cadence:result['cadence89']=g.preview_proof()
            if strict:result['replace_retries']=g.replace_retries89
            if strict or tag in ('compare89syncReference','compare89syncGrouped','compare89syncTables',
                       'compare89syncScalars','compare89syncWrites','compare89syncRegisters',
                       'compare89syncSerial','compare89syncSerialCells',
                       'compare89syncCadence','compare89syncCadenceFast'):
                x=g.guest_exceptions
                assert not x.stopped and x.event_count>0
                result['faults']=dict(count=x.event_count,records=len(x.events),
                    tail=sha256(json.dumps(list(x.events),sort_keys=True).encode()).hexdigest(),
                    irq=sorted(g.irq_counts.items()))
            if trace=='fast' or fast_preview:
                result['preview']=g.preview89.report()
            (out/'completion89.json').write_text(json.dumps(result,indent=2))
            print('end of observation',result,flush=True)
        finally:
            if hasattr(g,'paint89'):
                (out/'paint89.json').write_text(json.dumps(g.paint89.frames,indent=2))
            if hasattr(g,'gc89'):
                (out/'gc89.json').write_text(json.dumps(g.gc89.report()))
            if getattr(g,'panel_trace',False):
                (out/'panel89.json').write_text(json.dumps(g.panel89,indent=2))
            g.stock_renderer.close()
            if getattr(g,'cost',None):
                g.cost.mark('shutdown')
                (out/'cost89.json').write_text(json.dumps(g.cost.marks,indent=2))
            (out/'uart.bin').write_bytes(bytes(g.uart.output))
            (out/'mmc89.json').write_text(json.dumps(card.reads))
            # A rejected dispatcher may fail before bind. Preserve that
            # exception and never fabricate an empty observation.
            if hasattr(g,'writes'):
                (out/'draw89.json').write_text(json.dumps(g.writes))
            if hasattr(g,'runs'):
                (out/'busy89.json').write_text(json.dumps(g.runs.most_common(64)))


if __name__=='__main__':
    run(*sys.argv[1:])
