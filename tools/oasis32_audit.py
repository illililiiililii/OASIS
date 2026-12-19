"""OASIS A004 package and actual emulator write scope. Never replays an installer."""
import configparser
import json
from build_gd13my_bench_metadata import verify_inventory
from stage_gd13my_media import inventory
from oasis30_cycle import A004_ROOT, A004_MANIFEST, A003_ROOT, A003_MANIFEST, lab
from oasis32_package import AFTER, BEFORE, DRIVER

RUN=A004_ROOT.parent/'cycle-A004'


def package():
    assert lab.file_hash(A004_ROOT/'manifest.json')==A004_MANIFEST
    assert lab.file_hash(A003_ROOT/'manifest.json')==A003_MANIFEST
    actual=inventory(A004_ROOT/'USB')
    assert actual==json.loads((A004_ROOT/'manifest.json').read_bytes())['files']
    stock=inventory(lab.OEM)
    assert len(stock)==44 and stock.keys()==actual.keys()
    diff=sorted(k for k in actual if stock[k]!=actual[k])
    assert set(diff)=={'gd13my/app.hdr','gd13my/app.spd.000','gd13my/install.crc',
                       'gd13my/install.ini','i30_2013.ver'},diff
    usb=A004_ROOT/'USB'
    meta={name:(usb/'GD13MY'/name).read_bytes() for name in ('install.ini','install.crc')}
    meta['i30_2013.ver']=(usb/'i30_2013.ver').read_bytes()
    assert meta['i30_2013.ver'].split(b'|')[2]==b'GD13MY.KOR.SOP.00.061'
    verify_inventory(lab.OEM,usb/'GD13MY',meta)
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read_string((A004_ROOT/'USB/GD13MY/install.ini').read_bytes().decode('utf-8'))
    assert all(cfg.getint(k,'install')==int(k=='app') for k in
               ('app','acc','map','micom','bluetooth','bsp'))
    assert cfg.getint('app','format')==cfg.getint('option','partitioning')==0
    previous=json.loads((A003_ROOT/'installed.json').read_bytes())
    installed=json.loads((A004_ROOT/'installed.json').read_bytes())
    assert len(previous)==123 and previous[DRIVER]==BEFORE and installed==previous|{DRIVER:AFTER}
    abi=json.loads((A004_ROOT.parent/'mix2-worker/abi.json').read_bytes())['i30usb.dll']
    assert abi['device_build'] and abi['video_decoder']=='h264bsd' and abi['usb_guidance']
    assert abi['vid1_policy']=='blocked-no-physical-fence'
    assert abi['sha256']==AFTER==lab.file_hash(A004_ROOT.parent/'mix2-worker/i30usb.dll')
    return dict(files=len(actual),changed=diff,driver=AFTER,manifest=A004_MANIFEST,
                app_only=True,format=False,partitioning=False,dsp=abi['vid1_policy'])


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


if __name__=='__main__':
    if not __debug__: raise ValueError('Assertions required')
    print(json.dumps(dict(package=package(),install=scope('install'),restore=scope('restore')),indent=2))
