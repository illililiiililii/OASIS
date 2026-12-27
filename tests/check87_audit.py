"""Independent offline readback of the pinned profile from install through cold return."""
from hashlib import sha256
from contextlib import ExitStack
import json

from check87_cycle import (lab, AppPartitionOverlay, HOME, PREF, SEED, STEPS,
                           baseline, read_sectors, read_files, mount)
from check87_live import chain, ORIGINAL, config


def check_step(folder, journals, expected, prior, phase):
    rep=json.loads((folder/'report.json').read_bytes())
    assert rep['write_scope']=='volatile' and rep['stop']=='guest_stopped'
    assert rep['timer']['block_clock']=='native' and rep['disk_write_errors']==0
    assert not any(rep[k] for k in ('error','fault','first_backing_error'))
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,journals))
        image=AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                  stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,journals)
        current=lab.read_update_journal(journals[-1][0],parts)
        for offset,count in ((4098,16),(0x81002,16),(0xcd002,64)):
            assert not any(lab.DISK_START_LBA+i in current for i in range(offset,offset+count))
        overlays=[sum(p['lba'][0]<=x<=p['lba'][1] for x in current) for p in parts]
        assert overlays==[p['overlay_sectors'] for p in rep['internal_partitions']]
        assert sum(overlays)==len(current) and not overlays[1]
        with mount(image,parts,sectors,0) as app:
            files=read_files(app)
            flag=app.readbytes('/install.a') if '/install.a' in files else None
            if phase=='prepared':
                assert flag==b'\x01'
                del files['/install.a']
            else:
                assert flag is None
            assert files==expected
        with mount(image,parts,sectors,2) as fs:
            cfg=read_files(fs)
        pref=config(image,parts,sectors)
        assert len(pref)==8118 and pref[1631]==18 and sha256(pref).hexdigest()==PREF
        changes=sorted(k for k in set(cfg)|set(prior) if cfg.get(k)!=prior.get(k))
    snap=dict(pin=journals[-1][1],overlay_sectors=overlays,app_count=len(files),
              marker=flag.hex() if flag else None,settings_count=len(cfg),changed_from_user_snapshot=changes)
    if phase=='cold':
        assert not overlays[0] and rep['usb_storage'] is None and rep['stock_menu']['menu_rendered']
        snap['cold_menu']=True
    else:
        assert lab.installer_stage_passed(phase,rep) and rep['requested_stage_passed']
        if phase=='prepared':
            assert rep['staged_usb']['files_verified']==44
        else:
            assert not overlays[2]
            tr=rep['native_installer']
            assert tr['marker_delete_return']['r0']==tr['apply_common_return_one']['r0']=='0x1'
            assert 'app_header_md5_ok' in tr and 'manifest_crc_parent' in tr
            assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'}&tr.keys()
            snap['marker_delete']=tr['marker_delete_return']['ticks']
        budget=json.loads((folder/'capacity.json').read_bytes())
        snap['budget']={}
        for k in ('0','2'):
            b=budget[k]
            assert len(set(b['final_used_bytes']))==1 and len(b['peak_used_bytes'])==2
            peak=max(b['peak_used_bytes'])
            snap['budget'][k]=dict(peak=peak,min_free=b['data_capacity_bytes']-peak,
                                   final=b['final_used_bytes'][0],writes=b['observed_sector_writes'])
    return snap


def audit():
    if not __debug__:
        raise ValueError('assertions required')
    paths=chain('after')
    assert len(paths)==7 and paths[0]==SEED
    info=baseline()
    stock,app=[{k:bytes.fromhex(v['sha256']) for k,v in info[key].items()}
               for key in ('stock_app','a009_app')]
    from check87_cycle import observe
    prior,summary=observe(paths[:1],stock)
    results=dict(seed=summary,settings_sha256=PREF)
    for i,(path,pin) in enumerate(paths[1:],1):
        step=STEPS[(i-1)%3]
        expected=stock if i in (1,5,6) else app
        assert path.parent.parent==HOME/ORIGINAL
        results[path.parent.name]=check_step(path.parent,paths[:i+1],expected,prior,step)
    return results


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
