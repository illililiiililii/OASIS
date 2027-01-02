"""Volatile R13 repeat and designated R14 menu runs. Keep the original menu sample and wait for a coherent user volume."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import runpy
import sys

from check_a011_user_data import settings

BASE=7997438
COUNT=131072
QUIET=1024
BOUND=5*32768


def disk3(card):
    """Read the same seed and completed writes without disturbing the guest's next read."""
    src=card.image
    pos=src.position
    try:
        src.seek(0)
        mbr=src.read(512)
        first,n=unpack_from('<II',mbr,446+32+8)
        if first+card.first_lba!=BASE or n!=COUNT or mbr[510:]!=b'\x55\xaa':
            raise ValueError('unexpected DiskA3')
        src.seek(first*512)
        data=bytearray(src.read(n*512))
    finally:
        src.seek(pos)
    if len(data)!=COUNT*512:
        raise ValueError('short settings read')
    for overlay in (card.initial_sectors,card.overlay):
        for lba,sector in overlay.items():
            if not BASE<=lba<BASE+COUNT:
                if overlay is card.overlay:
                    raise ValueError('cold write outside settings')
                continue
            if len(sector)!=512:
                raise ValueError('bad settings sector')
            i=(lba-BASE)*512
            data[i:i+512]=sector
    return data


def checkpoint(card,marks,tick,*,defer=False):
    elapsed=tick-marks['menu_rendered']
    if elapsed<0 or elapsed>BOUND or card.first_backing_error is not None:
        # Preserve numeric evidence even if the OEM observer cannot finish its report.
        # Never emit disk contents, user setting names, UART bytes or exception messages.
        samples = marks.get('settings_observations', ())
        last = samples[-1] if samples else {}
        print('cold checkpoint failed', dict(elapsed=elapsed, samples=len(samples),
              first=marks['menu_rendered'], last=last.get('ticks'), owned=last.get('owned'),
              invalid=sum('error' in row for row in samples),
              first_write=samples[0]['writes'] if samples else None, last_write=last.get('writes'),
              started=card.write_outcomes['started'], completed=card.write_outcomes['completed'],
              busy=card.write_lba is not None or bool(card.write_payload),
              backing_error=card.first_backing_error is not None,
              deferred=len(marks.get('settings_deferred', []))), file=sys.stderr, flush=True)
        raise ValueError('no clean bounded cold checkpoint')
    writes=card.write_outcomes
    if any(n for k,n in writes.items() if k not in ('started','completed')):
        raise ValueError('guest write error')
    samples=marks.setdefault('settings_observations',[])
    if (writes['started']!=writes['completed'] or card.write_lba is not None or card.write_payload):
        return False
    n=writes['completed']
    prior=samples[-1] if samples else None
    if prior and prior['writes']==n and ('owned' not in prior or tick-prior['ticks']<QUIET):
        return False
    data=disk3(card)
    row=dict(ticks=tick,writes=n,sha256=sha256(data).hexdigest())
    samples.append(row)
    try:
        row['owned']=settings(data)
    except ValueError as e:
        # Record incomplete snapshots. They can never form either accepted endpoint.
        row['error']=str(e)
        return False
    if not prior or prior['writes']!=n or 'owned' not in prior:
        return False
    if (prior['sha256'],prior['owned'])!=(row['sha256'],row['owned']):
        raise ValueError('untracked settings change')
    if defer:
        marks['settings_pending']=tick
        return False
    marks['settings_confirmed']=tick
    return True


def poll_commit(card,marks,tick):
    """Only commit at the next device poll, before the CPU checks its stop flag."""
    pending=marks.get('settings_pending')
    if pending is None or tick==pending:return False
    if tick<pending or tick-marks['menu_rendered']>BOUND or card.first_backing_error is not None:
        raise ValueError('invalid terminal poll')
    last=marks['settings_observations'][-1]
    writes=card.write_outcomes
    if last['ticks']!=pending or any(n for k,n in writes.items() if k not in ('started','completed')):
        raise ValueError('unclean terminal poll')
    del marks['settings_pending']
    if (writes['started']!=last['writes'] or writes['completed']!=last['writes']
            or card.write_lba is not None or card.write_payload):
        marks.setdefault('settings_deferred',[]).append([pending,tick,writes['started'],writes['completed']])
        return False
    marks['settings_confirmed']=pending
    marks['settings_polled']=dict(ticks=tick,writes=last['writes'])
    validate(marks)
    return True


def validate(marks,final=None):
    samples=marks['settings_observations']
    if len(samples)<2 or 'settings_pending' in marks or 'settings_confirmed' not in marks:
        raise ValueError('unconfirmed cold snapshot')
    a,b=samples[-2:]
    if 'settings_polled' in marks:
        poll=marks['settings_polled']
        if (not b['ticks']<poll['ticks']<=marks['menu_rendered']+BOUND or poll['writes']!=b['writes']):
            raise ValueError('invalid terminal poll')
    if (not marks['menu_event']<=marks['menu_rendered']<=samples[0]['ticks'] or
            b['ticks']!=marks['settings_confirmed'] or b['ticks']-marks['menu_rendered']>BOUND or
            b['ticks']-a['ticks']<QUIET or a['writes']!=b['writes'] or
            'error' in a or 'error' in b or not 0<a['owned']==b['owned'] or
            a['sha256']!=b['sha256'] or (final is not None and b['sha256']!=final)):
        raise ValueError('unconfirmed cold snapshot')


def expected_inputs(root,profile):
    base=Path(__file__).resolve().parents[2]/'Workspace/astra88'
    if root==base/'A011-R17P-enhanced-cycle1' and profile=='candidate':
        return 3
    if root in (base/'A011-R15-enhanced-cycle1',base/'A011-R16-enhanced-cycle1',base/'A011-R17-enhanced-cycle1') and profile in ('candidate','rollback'):
        return 3 if profile=='candidate' else 6
    if root in (base/'A011-R13-enhanced-cycle2',base/'A011-R15-enhanced-cycle2',base/'A011-R17-enhanced-cycle2') and profile in ('candidate','rollback'):
        return 9 if profile=='candidate' else 12
    for edition,install in (('enhanced','candidate'),('base','factory89')):
        for cycle,prefix in (('cycle1',0),('cycle2',6)):
            if root==base/f'A011-R14-{edition}-{cycle}' and profile in (install,'rollback'):
                return prefix+(3 if profile==install else 6)
    raise ValueError('unreviewed cold profile or cycle')


def main():
    import verify_gd13my_oem_media as bench
    profile,menu,observer,*args=sys.argv[1:]
    frame=Path(args[args.index('--frame')+1])
    step={'candidate':'install-cold','factory89':'install-cold','rollback':'restore-cold'}[profile]
    root=frame.parent.parent
    count=expected_inputs(root,profile)
    if (not __debug__ or frame!=root/step/'oem.png' or frame.parent.resolve(strict=True)!=frame.parent or
            '--volatile-writes' not in args or '--without-usb' not in args or
            args.count('--update-journal')!=count or
            '--stop-after' in args or '--usb-disk' in args):
        raise ValueError('fixed repeat cold only')
    deferred=root.name.startswith(('A011-R14-','A011-R15-','A011-R16-','A011-R17-','A011-R17P-'))
    class Confirmed(bench.OemMediaRun):
        def cold_menu_confirmed(self,ticks):
            if deferred and 'settings_polled' in self.stock_menu:
                validate(self.stock_menu)
                return True
            return checkpoint(self.card,self.stock_menu,ticks,defer=deferred)

        def poll_devices(self,cpu):
            if (deferred and self.stock_menu is not None and 'settings_pending' in self.stock_menu
                    and self.clock_units>=self.next_poll_units
                    and poll_commit(self.card,self.stock_menu,self.clock_ticks())):
                self.closing.set()
            super().poll_devices(cpu)
    bench.OemMediaRun=Confirmed
    runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/av11_cold.py'),run_name='__main__')


if __name__=='__main__':main()
