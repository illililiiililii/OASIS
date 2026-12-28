"""Windowed read-only USB transport for a pinned local OEM observer."""
import json
from pathlib import Path
import runpy
import sys
from hashlib import sha256
import verify_gd13my_oem_media as bench
from oasis89_window import Window89,ReadOnlyUsbStorage
from oasis26_oem import WORK,OPS,STOCK,MEDIA,BUILD,OEM,REPLAY

HOME=WORK/'astra88'
BASELINE='ea03f1575cd8a8e3a21002e9b8179e3bab9406de86976d2cba363f43e06b1581'

SLIM='1a57427f271c22049d557e94c88eebf16d7eb15584942d874a09772f1a1c30a6'


def alignment(prior,actual):
    """A stopped read is a prefix, never count it as a baseline completion."""
    assert len(actual)==len(prior)==128
    for k,(old,new) in enumerate(zip(prior,actual,strict=True)):
        assert old['opcode']==new['opcode']=='28'
        assert old['lba']==new['lba'] and old['requested_bytes']==new['requested_bytes']==1048576
        assert new['data_sent']==1048576 and new['status_sent']==13
        if k<127 or old['status_sent']:
            assert old['data_sent']==new['data_sent'] and old['status_sent']==13
        else:
            assert 0<old['data_sent']<=new['data_sent'] and not old['data_sent']%512
    return dict(ranges=len(actual),tags=all(a['tag']==b['tag'] for a,b in zip(prior,actual)),
                complete=sum(a['status_sent']==13 for a in prior),last_seen=prior[-1]['data_sent'])


def bind(args):
    def value(s):
        assert args.count(s)==1
        return args[args.index(s)+1]
    out=Path(value('--frame')).parent
    assert out.resolve()==out and out.name in ('install-prepared','restore-prepared')
    slim=out.parent==HOME/'enhanced89slimW'
    ahead=out.parent==HOME/'enhanced89firstW'
    if not slim and not ahead and out.parent!=HOME/'enhanced89selectW':
        raise ValueError('unexpected USB window test path')
    assert args[1]==str(OPS) and OPS.resolve()==OPS
    assert value('--stop-after')=='prepared' and value('--seconds')=='3000'
    assert value('--boot-clock-mhz')=='4.5' and '--volatile-writes' in args and '--staged-usb-32k' in args
    assert Path(value('--disk'))==STOCK and Path(value('--media'))==MEDIA
    assert Path(value('--trace-installer'))==OEM/'install.exe'
    assert Path(value('--ram-journal'))==out/'writes.bin'
    assert Path(value('--usb-disk'))==BUILD/'oem-full-execution/stock-usb.img'
    first=out.name=='install-prepared'
    assert Path(value('--ui-replay'))==(REPLAY if first else out.parent/'consent.json')
    up='A010-compact18pc-PC-HOLD' if slim else 'A010-select18pc-PC-HOLD'
    if ahead:up='A010-first18pc-PC-HOLD'
    assert Path(value('--staged-usb'))==HOME/(up if first else 'A010-select12pc-PC-HOLD')
    basis=HOME/('enhanced89slimA' if slim else 'enhanced89selectA')/'install-prepared/report.json'
    raw=basis.read_bytes()
    assert basis.resolve()==basis and sha256(raw).hexdigest()==(SLIM if slim else BASELINE)
    previous=json.loads(raw)
    assert previous['stop']=='time_limit' and not previous['requested_stage_passed']
    return previous['usb_storage'] if first else None


def arm(previous):
    if not __debug__ or bench.ReadOnlyUsbStorage is not ReadOnlyUsbStorage:
        raise ValueError('require unmodified storage transport')
    class Metered(Window89):
        view_bytes=0
        views=0
        aligned=None

        def write(self,endpoint,data):
            if previous and self.aligned is None and self.commands['28']==previous['scsi']['28']:
                assert not self.incoming
                have=super().report()['recent_block_transfers']
                self.aligned=dict(at=self.commands['28'],**alignment(previous['recent_block_transfers'],have))
            super().write(endpoint,data)
            if self.incoming and isinstance(self.incoming[0],memoryview):
                self.view_bytes+=len(self.incoming[0])
                self.views+=1

        def report(self):
            return dict(super().report(),window89=dict(n=self.views,total=self.view_bytes,reference=self.aligned))
    bench.ReadOnlyUsbStorage=Metered


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    arm(bind(sys.argv))
    runpy.run_path('tools/av9_observe.py',run_name='__main__')
