"""Close one existing USB-free cold observation after verifying its exact live PNG."""
from check89_minimal import lab,digest,check_step,read_disk,snapshot,json
from check89_factory_cycle import WORK
from av11_cold import reference


def cold(work,js,prior,stock,target,result):
    if not __debug__ or work!=WORK or work.resolve()!=WORK:
        raise ValueError('wrong private work area')
    known={
        'consent.json':'1a338f1109e700b3956b7f828f1ac224793a8d9332776fe22c11489b39a45918',
        'install-applied.json':'3192a013e93513ac4b0f40b26a7f9f96ebd7f753d6e0732dc879b8f29d4829ec',
        'install-applied/oem.mmc':'3797de3723f87ee7e40e558eb0d91b93c0dadb26164ccffc680d37fe7ec1aeee',
        'install-cold/report.json':'43d4cd76e2920b6f62ffed638d0b5c59953d308c77ae49bb899b37c25eeab8c0',
        'install-cold/writes.bin':'9ad3c2597b0be916d7ed0b8a451f9e28a4f2db85882430e6be9df83edb279274'}
    for filename,pin in known.items():
        p=work/filename
        assert p.resolve()==p and digest(p)==pin
    saved=json.loads((work/'install-applied.json').read_bytes())
    assert saved==json.loads(json.dumps(result))|{k:saved[k] for k in ('install-prepared','install-applied')}
    pending=work/'install-cold.json'
    assert not pending.exists() and not (work/'restore-prepared').exists()
    report=json.loads((work/'install-cold/report.json').read_bytes())
    assert report['usb_storage'] is None and report['stock_menu']['menu_rendered']
    reference('factory89',work/'install-cold/oem.png')
    for low,high in report['overlay_lba_ranges']:
        for start,count in ((4098,16),(0x81002,16),(0xcd002,64)):
            assert high<lab.DISK_START_LBA+start or low>=lab.DISK_START_LBA+start+count
    for kind in ('prepared','applied','cold'):
        name='install-'+kind
        p=work/name/'writes.bin'
        assert p.resolve()==p
        pin=known['install-cold/writes.bin'] if kind=='cold' else saved[name]['pin']
        assert digest(p)==pin
        with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(p):
            js.append((p,pin))
            lab.check(lab.STOCK,js)
        step=check_step(work/name,js,stock if kind=='prepared' else target,prior,kind)
        if kind!='prepared':
            with lab.hold(lab.STOCK,lab.MEDIA,js):
                step['raw']=snapshot(read_disk(js),'apply',stock,target)
            assert step['raw']['members']==len(target)
        if kind!='cold':assert json.loads(json.dumps(step))==saved[name]
        result[name]=step
    with pending.open('x') as out:json.dump(result,out,indent=2)
    print('verified existing install-cold, live-encoder equality',pin,flush=True)
