"""R16.1 or R17 content/placement rehearsal only. Never substitute this for OEM CE installation."""
from hashlib import sha256
from io import BytesIO
import json

from av9_inventory import snapshot,PyFatBytesIOFS
from check_a011_cycle import lab,SEED,ORDER,read_disk
from check_oasis93_completion import COLD,RUN
from check_oasis93_retention import SECTOR,END
from check_oasis93_side import OWN,TARGET,SIDE,app_files,read
from check_oasis94_build import NAV


class Volatile(BytesIO):
    """Leave the private RAM buffer readable after the filesystem unmount."""
    def close(self):
        self.flush()


def admission(before,stock,target,release):
    if type(release)!=bool or set(target)-set(stock)!=OWN or len(stock)!=119 or len(target)!=126:
        raise ValueError('wrong APP generation')
    if before!=(target if release else stock) or stock[TARGET]!=target[TARGET]:
        raise ValueError('foreign APP, no replacement or removal')


def contents(pair):
    items=list(app_files(*pair))
    result={name.casefold():data for name,data in items}
    if len(items)!=len(result) or TARGET in result:raise ValueError('RBMedia must not be in the delta')
    return result


def apply(volume,stock,target,payload,release):
    assert type(volume)==bytes and len(volume)==524288*512
    assert set(payload)=={k for k,v in target.items() if stock.get(k)!=v}-(OWN if release else set())
    expected=stock if release else target
    assert all(sha256(v).digest()==expected[k] for k,v in payload.items())
    disk=Volatile(volume)
    with PyFatBytesIOFS(disk) as fs:
        names={p.casefold():p for p in fs.walk.files('/')}
        before={k:sha256(fs.readbytes(p)).digest() for k,p in names.items()}
        admission(before,stock,target,release)
        if release:
            for name in sorted(OWN):fs.remove(names[name])
        for name,data in payload.items():
            if name in names:
                path=names[name]
                fs.remove(path)
            else:
                assert not release and name in OWN
                path=names[NAV].rsplit('/',1)[0]+'/'+name.rsplit('/',1)[1]
                assert path.casefold()==name
            with fs.openbin(path,'x') as out:
                assert out.write(data)==len(data)
    result=disk.getvalue()
    BytesIO.close(disk)
    assert result[SECTOR*512:END*512]==volume[SECTOR*512:END*512]
    return result


def verify(*, r17=False):
    if r17:
        from check_oasis95_stage import UP,BACK,PINS,readback
    else:
        from check_oasis94_stage import UP,BACK,PINS,readback
    if not __debug__:raise ValueError('assertions required')
    first=RUN/'restore-cold.json'
    assert first.resolve(strict=True)==first and lab.file_hash(first)==COLD
    state=json.loads(first.read_bytes())
    steps=[SEED]+[(RUN/k/'writes.bin',state[k]['pin']) for k in ORDER]
    with lab.hold(lab.STOCK,lab.MEDIA,steps):
        data=bytes(read_disk(steps))
        assert sha256(data).hexdigest()==state['restore-cold']['raw']['volume_sha256']
    original,updated,proof=readback()
    stock,target=({k:bytes.fromhex(v) for k,v in d.items()} for d in (original,updated))
    payloads=[contents(read(root/'USB/GD13MY',pin)) for root,pin in zip((UP,BACK),PINS,strict=True)]
    rows=[]
    for i in range(5):
        release=not i%2
        if i:data=apply(data,stock,target,payloads[int(release)],release)
        row=snapshot(data,'rollback' if release else 'apply',stock,target)
        rb=row['resources'][TARGET]
        assert rb['first']==14812 and rb['last']==167578 and not rb['transitions']
        assert row['members']==(119 if release else 126)
        assert row['differing']==(0 if release else 18)
        rows.append(dict(step=i,kind='start' if not i else 'restore' if release else 'install',
                         files=row['members'],changed=row['differing'],owned=row['owned'],
                         original_media=[rb['first'],rb['last']],fat_copies_equal=True,
                         nav_runs=1+len(row['resources'][NAV]['transitions']),
                         side_runs=None if release else 1+len(row['resources'][SIDE]['transitions'])))
    assert lab.file_hash(first)==COLD
    return dict(source=COLD,pins=proof['pins'],rollback=proof['rollback_pins'],rows=rows,
                ram_only=True,allocator='PyFatFS',ce_menu=False,ce_cold_boot=False,
                power_loss_tested=False,physical=False,release=False)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
