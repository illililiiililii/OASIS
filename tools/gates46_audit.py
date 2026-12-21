"""Audit all phases of a local non-emergency APP return, including user data changes."""
import json
from pathlib import Path
import sys
from gates46_resume import (AppPartitionOverlay, OPTIONS, PROBES, mount, read_files, stock,
                            read_sectors, sha256)
from gates46_return import (lab, baseline, EXTRA, RB, HOME, STEPS, FOLLOW_ROOT,
                            FOLLOW_JOURNALS)
from oasis40_cycle import FOLLOW_RESTORE

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis46'


def diff(a,b):
    return [p for p in sorted(a.keys()|b.keys()) if a.get(p)!=b.get(p)]


def evidence(image,journals):
    parts,data=read_sectors(image,journals)
    with mount(image,parts,data,0) as fs:
        disk=read_files(fs)
        marker=fs.readbytes('/install.a').hex() if '/install.a' in disk else None
    with mount(image,parts,data,2) as fs:
        cfg=read_files(fs)
    return disk,marker,cfg


def inspect(folder,stage,branch):
    path=folder/'writes.bin'
    report=json.loads((folder/'report.json').read_bytes())
    partitions=report['internal_partitions']
    counts=[p['overlay_sectors'] for p in partitions]
    ranges=report['overlay_lba_ranges']
    for low,high in ranges:
        assert any(p['lba'][0]<=low<=high<=p['lba'][1] for p in partitions if p['index'] in (0,2))
        for offset,n in ((4098,16),(0x81002,16),(0xcd002,64)):
            start=lab.DISK_START_LBA+offset
            assert high<start or low>=start+n
    assert counts[1]==0 and sum(counts)*516==path.stat().st_size
    item=dict(journal=lab.file_hash(path),report=lab.file_hash(folder/'report.json'),
              sectors=counts,spans=len(ranges),protected_writes=0)
    if stage=='cold':
        assert report['usb_storage'] is None and report['stock_menu']['menu_rendered']
        lab.reference('rollback',folder/'oem.png')
        serial=(folder/'oem.serial.log').read_bytes()
        item['observed_emulator_signatures']=[x.decode() for x in (
            b'DSP_RunCmd RESTARTED after DSP fault',b'ddi.dll+0x00004e04',b'btHAbigP.exe+0x00023b60')
            if x in serial]
        assert b'CStateUpgrade::onEntr' not in serial and b'install.a exist' not in serial
        item.update(screen=lab.file_hash(folder/'oem.png'),menu=True,usb=False)
    else:
        assert lab.installer_stage_passed(stage,report) and report['requested_stage_passed']
        if stage=='prepared':
            assert report['staged_usb']['files_verified']==44
        else:
            trace=report['native_installer']
            assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'} & trace.keys()
            assert 'manifest_crc_parent' in trace and counts[2]==0
            serial=(folder/'oem.serial.log').read_bytes()
            assert b'[INSTALL] normal mode' in serial
            cap=json.loads((folder/'capacity.json').read_bytes())
            item.update(normal=True,marker_delete=trace['marker_delete_return']['r0'],
                        delete_fail_messages=serial.count(b'DeleteFile: FAIL'),
                        minimum_free={k:d['data_capacity_bytes']-max(d['peak_used_bytes']) for k,d in cap.items()},
                        native_ucomh=report.get('native_ucomh',{}))
            for k,min_mb in (('0',32),('2',8)):
                assert item['minimum_free'][k]>=min_mb<<20
    if stage!='prepared':
        snap=json.loads(folder.with_suffix('.json').read_bytes())
        assert snap['members']==119+(2 if branch=='resume' else 0) and snap['differing']==0
        item.update(stock_matches=119,rb=snap['resources'][RB],volume=snap['volume_sha256'],
                    noncontiguous=[k for k,v in snap['resources'].items() if not v['contiguous']])
    return item


def audit(branch,label):
    assert label.isalnum() and branch in ('resume','restore','previous')
    previous=branch=='previous'
    prefix='restore' if previous else branch
    fault=branch=='resume'
    target=FOLLOW_ROOT/'cycle-A009' if previous else HOME/label
    js=[(FOLLOW_ROOT/('cycle-A009/install-'+stage)/'writes.bin',pin)
        for stage,pin in zip(STEPS,FOLLOW_JOURNALS,strict=True)]
    if fault:
        patch=target/'synthetic.bin'
        js=js[:1]+[(patch,lab.file_hash(patch))]
    initial=len(js)
    saved=DOC/(branch+'.json')
    pins=json.loads(saved.read_bytes()) if saved.is_file() else None
    if pins:assert pins['seeds']==[h for _,h in js]
    results={}
    for stage in STEPS[int(fault):]:
        folder=target/(prefix+'-'+stage)
        info=inspect(folder,stage,branch)
        if previous:assert info['journal']==FOLLOW_RESTORE[STEPS.index(stage)]
        if pins:
            assert info['journal']==pins['phases'][stage]['journal']
            assert info['report']==pins['phases'][stage]['report']
        results[stage]=info
        js.append((folder/'writes.bin',info['journal']))
    factory=stock()
    expected=factory|({k:sha256(x).digest() for k,x in PROBES.items()} if fault else {})
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.STOCK.open('rb') as a,lab.MEDIA.open('rb') as m:
        im=AppPartitionOverlay(m,a)
        im.seek(0)
        parts=lab.disk_partition_ranges(im.read(512))
        original,flag,settings=evidence(im,js[:initial])
        if fault:
            assert flag and original['/application/navi/gddnavi.exe']!=factory['/application/navi/gddnavi.exe']
        else:
            assert flag is None and set(original)-set(factory)==EXTRA
            assert original=={k:bytes.fromhex(v['sha256']) for k,v in baseline()['a009_app'].items()}
        prev=settings
        for i,(stage,info) in enumerate(results.items(),initial+1):
            current,flag,cfg=evidence(im,js[:i])
            if stage=='prepared':
                assert flag and len(flag)==2 and set(current)-{'/install.a'}==set(original)
            else:
                assert flag is None and current==expected and not EXTRA.intersection(current)
            if fault:
                assert all(cfg[p]==sha256(x).digest() for p,x in OPTIONS.items())
            writes=lab.read_update_journal(js[i-1][0],parts)
            info.update(marker=flag,config_files=len(cfg),config_delta=diff(prev,cfg),
                        touched_original_rb=sum(160216<=x<160216+152767 for x in writes))
            if stage=='applied':assert prev==cfg
            prev=cfg
    return dict(branch=branch,seeds=[h for _,h in js[:initial]],phases=results,
                cfg_net=diff(settings,prev),synthetic_data=fault)


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
