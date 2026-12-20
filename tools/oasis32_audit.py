"""OASIS A004 through A007 package and actual emulator write scope. Never replays an installer."""
import configparser
import sys
import json
from build_gd13my_bench_metadata import verify_inventory
from stage_gd13my_media import inventory
from oasis30_cycle import A004_ROOT, A004_MANIFEST, A003_ROOT, A003_MANIFEST, lab
from oasis32_package import AFTER, BEFORE, DRIVER

RUN=A004_ROOT.parent/'cycle-A004'


def package(wake=False, av=False, a005=False,a006=False,rear=False,utc=False):
    from oasis30_cycle import WAKE_ROOT, WAKE_MANIFEST
    from oasis32_wake import MANAGER,WAKE
    selected,manifest=(WAKE_ROOT,WAKE_MANIFEST) if wake else (A004_ROOT,A004_MANIFEST)
    from oasis30_cycle import AV_ROOT,AV_MANIFEST
    from oasis32_av import NAV,NEW,OLD
    if sum((wake,av,a005,a006,rear,utc))>1:
        raise ValueError('Choose a single package')
    if a006 or rear or utc:
        from oasis30_cycle import A005_ROOT,A006_ROOT,A006_MANIFEST
        from oasis34_package import NEW as SIX,PIN
        selected,manifest=A006_ROOT,A006_MANIFEST
        if rear or utc:
            from oasis30_cycle import REAR_ROOT,REAR_MANIFEST
            from oasis34_package import REAR as SIX
            selected,manifest=REAR_ROOT,REAR_MANIFEST
        if utc:
            from oasis30_cycle import UTC_ROOT,UTC_MANIFEST
            from oasis35_package import DLL,PIN as UTC_DRIVER
            selected,manifest=UTC_ROOT,UTC_MANIFEST
            SIX=SIX|{DRIVER:UTC_DRIVER}
    if a005:
        from oasis30_cycle import A005_ROOT,A005_MANIFEST
        selected,manifest=A005_ROOT,A005_MANIFEST
    if av:
        selected,manifest=AV_ROOT,AV_MANIFEST
    assert lab.file_hash(A004_ROOT/'manifest.json')==A004_MANIFEST
    assert lab.file_hash(A003_ROOT/'manifest.json')==A003_MANIFEST
    actual,diff=verify_media(selected,manifest)
    previous=json.loads((A003_ROOT/'installed.json').read_bytes())
    installed=json.loads((A004_ROOT/'installed.json').read_bytes())
    assert len(previous)==123 and previous[DRIVER]==BEFORE and installed==previous|{DRIVER:AFTER}
    if wake:
        assert json.loads((selected/'installed.json').read_bytes())==installed|{MANAGER.lower():WAKE}
    worker=A004_ROOT.parent/('mix5-worker' if av else 'mix2-worker')
    driver=NEW[DRIVER] if av else AFTER
    if a005:
        from oasis33_package import BINARY,PIN
        worker,driver=BINARY.parent,PIN
    if a006 or rear or utc:
        worker,driver=selected.parent/('probe9-worker' if rear else 'join-worker'),SIX[DRIVER]
        if utc:
            worker=DLL.parent
        prior=installed|{MANAGER.lower():WAKE}|NEW|{DRIVER:PIN}
        assert json.loads((A005_ROOT/'installed.json').read_bytes())==prior
        assert json.loads((selected/'installed.json').read_bytes())==prior|SIX
        assert lab.file_hash(worker/'i30nav.dll')==SIX[NAV]
        records=json.loads((worker/'abi.json').read_bytes())
        assert bool(records['i30usb.dll'].get('lab_return_probe'))==(rear or utc)
        assert all(records[k]['bounded_exit'] for k in ('i30usb.dll','i30nav.dll'))
    abi=json.loads((worker/'abi.json').read_bytes())['i30usb.dll']
    if a005:
        assert abi['prompt_pair_ms']==60 and abi['playback_slots']==4
        prior=installed|{MANAGER.lower():WAKE}|NEW
        assert json.loads((AV_ROOT/'installed.json').read_bytes())==prior
        assert json.loads((selected/'installed.json').read_bytes())==prior|{DRIVER:PIN}
        assert lab.file_hash(worker/'i30nav.dll')==prior[NAV]
    if av:
        assert abi['playback_slots']==4 and installed[NAV]==OLD
        assert lab.file_hash(worker/'i30nav.dll')==NEW[NAV]
        assert json.loads((selected/'installed.json').read_bytes())==installed|{MANAGER.lower():WAKE}|NEW
    assert abi['device_build'] and abi['video_decoder']=='h264bsd' and abi['usb_guidance']
    assert abi['vid1_policy']=='blocked-no-physical-fence'
    assert abi['sha256']==driver==lab.file_hash(worker/'i30usb.dll')
    return dict(files=len(actual),changed=diff,driver=driver,manifest=manifest,
                app_only=True,format=False,partitioning=False,dsp=abi['vid1_policy'])


def verify_media(selected,manifest):
    assert lab.file_hash(selected/'manifest.json')==manifest
    actual=inventory(selected/'USB')
    assert actual==json.loads((selected/'manifest.json').read_bytes())['files']
    stock=inventory(lab.OEM)
    assert len(stock)==44 and stock.keys()==actual.keys()
    diff=sorted(k for k in actual if stock[k]!=actual[k])
    assert set(diff)=={'gd13my/app.hdr','gd13my/app.spd.000','gd13my/install.crc',
                       'gd13my/install.ini','i30_2013.ver'},diff
    usb=selected/'USB'
    meta={name:(usb/'GD13MY'/name).read_bytes() for name in ('install.ini','install.crc')}
    meta['i30_2013.ver']=(usb/'i30_2013.ver').read_bytes()
    assert meta['i30_2013.ver'].split(b'|')[2]==b'GD13MY.KOR.SOP.00.061'
    verify_inventory(lab.OEM,usb/'GD13MY',meta)
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read_string((selected/'USB/GD13MY/install.ini').read_bytes().decode('utf-8'))
    assert all(cfg.getint(k,'install')==int(k=='app') for k in
               ('app','acc','map','micom','bluetooth','bsp'))
    assert cfg.getint('app','format')==cfg.getint('option','partitioning')==0
    return actual,diff


def scope(side):
    result={}
    for step in ('prepared','applied','cold'):
        folder=RUN/(side+'-'+step)
        obj=json.loads((folder/'report.json').read_bytes())
        parts=obj['internal_partitions']
        ranges=obj['overlay_lba_ranges']
        for low,high in ranges:
            assert any(p['lba'][0]<=low<=high<=p['lba'][1] for p in parts)
            for start,count in ((4098,16),(0x81002,16),(0xcd002,64)):
                assert high<lab.DISK_START_LBA+start or low>=lab.DISK_START_LBA+start+count
        entry=dict(journal=lab.file_hash(folder/'writes.bin'),report=lab.file_hash(folder/'report.json'),
                   sectors={p['index']:p['overlay_sectors'] for p in parts})
        if step=='cold':
            assert obj['usb_storage'] is None and obj['stock_menu']['menu_rendered']
            lab.reference('candidate' if side=='install' else 'rollback',folder/'oem.png')
            entry.update(usb=False,screen=lab.file_hash(folder/'oem.png'))
        else:
            assert lab.installer_stage_passed(step,obj) and obj['requested_stage_passed']
            if step=='prepared':
                assert obj['staged_usb']['files_verified']==44
            else:
                trace=obj['native_installer']
                assert {'manifest_crc_parent','app_header_md5_ok'}<=trace.keys()
                assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'}&trace.keys()
                assert not any(p['overlay_sectors'] for p in parts if p['index']!=0)
                cap=json.loads((folder/'capacity.json').read_bytes())
                entry['minimum_free']={k:v['data_capacity_bytes']-max(v['peak_used_bytes']) for k,v in cap.items()}
                assert entry['minimum_free']['0']>=32<<20 and entry['minimum_free']['2']>=8<<20
        if step!='prepared':
            snapshot=json.loads((folder.with_suffix('.json')).read_bytes())
            assert snapshot['members']==(123 if side=='install' else 119)
            assert snapshot['resources'][lab.TARGET]['contiguous']
            entry.update(snapshot=snapshot['volume_sha256'],members=snapshot['members'])
        result[step]=entry
    return result


def folder_delta(reports):
    from oasis32_view import Partition, PyFatBytesIOFS
    journals=[(RUN/(side+'-'+step)/'writes.bin',item['journal'])
              for side,stages in reports.items() for step,item in stages.items()]
    with lab.hold(lab.STOCK,lab.MEDIA,journals), lab.STOCK.open('rb') as app:
        parts=lab.disk_partition_ranges(app.read(512))
        changes={}
        def counts():
            with PyFatBytesIOFS(Partition(app,parts[0]['lba'],changes)) as fs:
                result={}
                for name in ['/',*fs.walk.dirs('/')]:
                    entry=fs.fs.root_dir if name=='/' else fs._get_dir_entry(name)
                    result[name.casefold()]=len(list(fs.fs.get_cluster_chain(entry.get_cluster())))
                return result
        before=counts()
        for path,pin in journals:
            assert lab.file_hash(path)==pin
            changes.update(lab.read_update_journal(path,parts))
        after=counts()
        assert before.keys()==after.keys()
        delta={k:after[k]-before[k] for k in before if after[k]!=before[k]}
        def allocated(stage):
            return json.loads((RUN/(stage+'.json')).read_bytes())['owned']
        assert sum(delta.values())==allocated('restore-cold')-allocated('initial')
        return delta


if __name__=='__main__':
    if not __debug__: raise ValueError('Assertions required')
    if sys.argv[1:] not in ([],['--wake'],['--av'],['--a005'],['--a006'],['--rear'],['--utc']): raise ValueError('unexpected profile')
    wake=sys.argv[1:]==['--wake']
    av=sys.argv[1:]==['--av']
    rear=sys.argv[1:]==['--rear']
    a006=sys.argv[1:]==['--a006']
    a005=sys.argv[1:]==['--a005']
    utc=sys.argv[1:]==['--utc']
    if utc:
        RUN=lab.WORK/'astra35/cycle-A007'
    elif rear:
        RUN=lab.WORK/'astra34/cycle-A006-rear'
    elif a006:
        RUN=lab.WORK/'astra34/cycle-A006'
    elif a005:
        RUN=lab.WORK/'astra33/cycle-A005'
    if av:
        RUN=A004_ROOT.parent/'cycle-A004-av'
    if wake:
        RUN=A004_ROOT.parent/'cycle-A004-wake'
    reports={side:scope(side) for side in ('install','restore')}
    print(json.dumps(dict(package=package(wake,av,a005,a006,rear,utc),**reports,folder_delta=folder_delta(reports)),indent=2))
