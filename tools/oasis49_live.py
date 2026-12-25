"""PC-only operator controls for the pinned phone trial. No driver changes."""
import sys
from time import monotonic
from pathlib import Path
import oasis47_phone as phone


def fm_ready80(m):
    if m.phase57 in ('aa', 'return'):
        return True
    # Manual rear leaves the trial in 'back'. Match the automatic four-frame
    # rule only after the numbered source and its final DMA have retired.
    return (m.phase57 == 'back' and getattr(m.args, 'stage64', None) == 'late71'
            and not m.manual_rear72 and not hasattr(m, 'pending74')
            and len(m.camera57) >= 2 and m.verified >= m.aa57_count + 4
            and not getattr(m, 'notarget61', False))


class Controls:
    def __init__(self, path):
        self.path=path
        path.mkdir(exist_ok=False)
        self.clear_at=None
        self.last=0
        self.cycles=0
        self.armed=None

    def rear(self,m,tick):
        self.armed=None
        self.cycles+=1
        self.clear_at=tick+3*phone.v.GUEST_TICKS_PER_SECOND
        if getattr(m, 'observe_rear72', None):
            m.observe_rear72(True)
        m.micom.report_rear_view(True)
        print('rear',self.cycles,tick,flush=True)
        m.report_media()

    def poll(self,m, *, snapshot_only=False):
        now=monotonic()
        tick=m.clock_ticks()
        if self.clear_at is not None and tick>=self.clear_at:
            m.micom.report_rear_view(False)
            self.clear_at=None
            if getattr(m, 'observe_rear72', None):
                m.observe_rear72(False)
            print('clear',self.cycles,tick,flush=True)
        if self.armed is not None and m.first:
            music,wave,loss,stops,deadline,target=self.armed
            stats=m.monitor.stats
            if (stats['loss_attempt']!=loss or stats['music_stop']!=stops or now>deadline or
                    (target and (stats['music_ack_failed'] or stats['pcm_error'] or stats['peer_goodbye']))):
                self.armed=None
                print('auto rear cancelled',tick,flush=True)
            elif (stats['music_data']>=max(music+2,target) and stats['wave_nonzero']>wave
                  and (not target or stats['music_ack_sent']>=target)):
                self.rear(m,tick)
        if now-self.last<.3:return
        self.last=now
        cmd=self.path/'input'
        if not cmd.exists():return
        args=cmd.read_text(encoding='ascii').split()
        if snapshot_only and args != ['screen']:
            return
        cmd.unlink()
        if not args:return
        op=args[0]
        print('operator',op,tick,flush=True)
        if op=='state':
            m.report_media()
        elif op=='end':
            m.closing.set()
        elif op=='screen':
            from PIL import Image
            _,frame=m.display.capture_rgb(m.cpu.mem_read,m.contains_ram)
            if frame and len(frame)>=1152000:
                tmp=self.path/'lcd.tmp'
                Image.frombytes('RGB',(800,480),bytes(frame[-1152000:])).save(tmp,format='PNG')
                tmp.replace(self.path/'lcd.png')
        elif op=='rear' and m.first and self.clear_at is None:
            self.rear(m,tick)
        elif op=='arm' and m.first and self.clear_at is None:
            stats=m.monitor.stats
            # A single PC-side trigger, evaluated only on the regular display
            # poll. Do not sleep the guest or synthesize audio to hit a target.
            self.armed=None
            if len(args)==1:
                target=0
            elif len(args)==2 and args[1].isdigit() and len(args[1])<=4:
                target=int(args[1])
                if not 2<=target<=4096 or target<stats['music_data']+2:
                    return
            else:
                return
            self.armed=(stats['music_data'],stats['wave_nonzero'],stats['loss_attempt'],
                        stats['music_stop'],now+60,target)
        elif op=='fm-cycle':
            if (len(args)==1 and getattr(m,'sync67',None) and m.authenticated and
                    m.verified and not m.reason and fm_ready80(m) and
                    not m.args.interruptions and not m.unresolved57 and self.clear_at is None
                    and self.armed is None and m.rear_camera.started is None):
                m.aa57_count=m.verified
                m.fm_verified57=False
                m.fm_cycle67=True
                m.source57(False)
            elif getattr(m.args, 'stage64', None)=='late71':
                m.record('fm-rejected80', phase=m.phase57, verified_since=m.verified-m.aa57_count)
        elif op=='nav':
            m.micom.request_display('navigation')
        elif op=='menu':
            m.menu_button.set()
        elif op in ('radio','media','dmb'):
            for down in (True,False):m.micom.panel_source(op,down)
        elif op in ('tap','drag') and m.projection_tap_sent and self.clear_at is None:
            try:xy=list(map(int,args[1:]))
            except ValueError:return
            if not all(0<=v<(480 if k%2 else 800) for k,v in enumerate(xy)):return
            if op=='tap' and len(xy)==2:m.tap(*xy)
            if op=='drag' and len(xy)==4:
                x,y,u,v=xy
                for i in range(7):
                    m.pointer.put((x+(u-x)*i//6,y+(v-y)*i//6,True))
                m.pointer.put((u,v,False))


if __name__=='__main__':
    if sys.argv[1:] not in (['--samsung','--dev48'],['--samsung','--dev49']):
        raise ValueError('choose a pinned physical phone test')
    from tempfile import mkdtemp
    root=Path(mkdtemp(prefix='live'+sys.argv[2][-2:]+'-',dir=phone.lab.WORK/'astra49'))
    print('control directory',root.name,flush=True)
    run=Controls(root/'controls')
    try:
        phone.main(run)
    finally:
        (run.path/'lcd.png').unlink(missing_ok=True)
        (run.path/'lcd.tmp').unlink(missing_ok=True)
