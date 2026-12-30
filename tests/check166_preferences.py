"""Cold .061 boot with only DiskA3 carried in memory from a real settings visit."""
from hashlib import sha256
import json
import sys

from check89_guest import main, lab, mount, ROOT, v
from check136_profiles import PANEL159
from check111_controls import TAGS, Controls, renderer
from check142_panel import Panel

MARKER='/i30-aa-usb-audio.opt'
SAMPLES=('visit12-media','visit17-media','visit22-home-return')


class Carry166:
    def __init__(self,n):
        if not __debug__ or not n.isascii() or not n.isdecimal() or not n.startswith('166'):
            raise ValueError('dedicated numbered trials only')
        self.tags=(PANEL159+n,TAGS[63]+n)
        self.saved=None
        self.rows=[]
        self.bounds=None

    def observe(self,tag,image,card,machine):
        assert type(image) is v.AppPartitionOverlay and type(card) is v.ReadOnlyHsMmc
        phase=len(self.rows)
        assert phase<2 and tag==self.tags[phase] and type(machine) is (Controls if phase else Panel)
        assert not card.overlay
        image.seek(0)
        parts=lab.disk_partition_ranges(image.read(512))
        bounds=tuple(parts[2]['lba'])
        assert parts[2]['index']==2 and parts[0]['lba'][1]<bounds[0]<=bounds[1]
        if phase:
            assert self.bounds==bounds and self.saved is not None
        else:
            self.bounds=bounds
        def local(sectors):
            return {k:bytes(b) for k,b in sectors.items() if bounds[0]<=k<=bounds[1]}
        def digest(sectors):
            h=sha256()
            for k,b in sorted(sectors.items()):
                assert bounds[0]<=k<=bounds[1] and len(b)==512
                h.update(k.to_bytes(4,'little')+b)
            return h.hexdigest()
        if phase:
            # Discard ALL second fixture DiskA3 entries, even those containing
            # a pre-created marker. Keep the fresh APP, TLS and receiver.
            current=card.initial_sectors
            other={k:b for k,b in current.items() if not bounds[0]<=k<=bounds[1]}
            assert set(other).isdisjoint(self.saved)
            card.initial_sectors=other|self.saved
            assert local(card.initial_sectors)==self.saved
        row={}
        self.rows.append(row)
        def record(name):
            pos=image.position
            try:
                changed=local(card.overlay)
                sectors=local(card.initial_sectors)|changed
                with mount(image,parts,sectors,2) as fs:
                    present=fs.exists(MARKER)
                    if present:
                        assert fs.isfile(MARKER) and fs.readbytes(MARKER)==b''
                assert name not in row
                row[name]=dict(usb=present,written_sectors=len(changed),digest=digest(sectors))
                if not phase and name==SAMPLES[1]:
                    self.saved=sectors
                print('preference166',phase,name,present,len(changed),flush=True)
            finally:
                image.seek(pos)
        record('before')
        assert row['before']['usb']==bool(phase)
        if phase:
            assert row['before']['digest']==self.rows[0][SAMPLES[1]]['digest']
        original=machine.report_key
        def watched(name):
            original(name)
            if name in SAMPLES:
                record(name)
        machine.report_key=watched


def run(n):
    from check166_preferences import Carry166 as Observer
    from check159_panel import audit
    from check112_audit import audit as usb_audit
    carry=Observer(n)
    assert not any((ROOT/tag).exists() for tag in carry.tags)
    target,pin,_=renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(carry.tags[0],'retire','stages',guest=Panel,home=True,renderer=63,preferences166=carry)
    first=audit(n)
    assert first['passed'] and [v['usb'] for v in carry.rows[0].values()]==[False,False,True,False]
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(carry.tags[1],'retire','stages',guest=Controls,home=True,renderer=63,preferences166=carry)
    second=usb_audit(n)
    assert [v['usb'] for v in carry.rows[1].values()]==[True,True,False,True]
    assert first['views']==second['visits']==23 and first['matched_video_frames']==second['frames']==42
    report=dict(physical=False,synthetic=True,partition='DiskA3',trial=n,settings=carry.rows,
                first=first,second=second)
    with (ROOT/carry.tags[1]/'preferences166.json').open('x') as f:
        json.dump(report,f,indent=2)
    print('verified166',n,flush=True)


if __name__=='__main__':
    number,=sys.argv[1:]
    run(number)
