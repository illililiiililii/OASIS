"""OASIS post-run disk and journal cross-check. No emulator or media writes."""
import json
import sys
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path

from audit_gd13my_oem_app import PyFatBytesIOFS, audit, bound_snapshot
from oasis30_cycle import lab
from oasis30_recovery import verify

DOC = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis30'


def folders(raw):
    with PyFatBytesIOFS(BytesIO(raw)) as fs:
        result = {}
        for name in ['/', *fs.walk.dirs('/')]:
            entry = fs.fs.root_dir if name == '/' else fs._get_dir_entry(name)
            result[name.lower()] = len(list(fs.fs.get_cluster_chain(entry.get_cluster())))
        return result


def run(label):
    if not __debug__ or label not in ('A002', 'A003'):
        raise ValueError('explicit local comparison required')
    root = lab.WORK/('astra30/cycle' if label == 'A002' else 'astra30/cycle-A003')
    installed = json.loads((DOC/(label+'-bound.json')).read_bytes())['audit']['binding']
    phases = [root/(side+'-'+step) for side in ('install','restore')
              for step in ('prepared','applied','cold')]
    entries = [(phase/'writes.bin', lab.file_hash(phase/'writes.bin')) for phase in phases]
    assert [pin for _,pin in entries[:3]] == installed['journals']
    report = {}
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,entries))
        for stage, phase in enumerate(phases):
            obj = json.loads((phase/'report.json').read_bytes())
            record = dict(journal=entries[stage][1], report=lab.file_hash(phase/'report.json'))
            if stage%3 == 2:
                profile = 'rollback' if stage==5 else 'candidate'
                lab.reference(profile, phase/'oem.png')
                assert obj['usb_storage'] is None and obj['stock_menu']['menu_rendered']
                record.update(frame=lab.file_hash(phase/'oem.png'), usb=False,
                              navi_assisted='Assisted' in (phase/'oem.mode.log').read_text())
            else:
                step = ('prepared','applied')[stage%3]
                assert obj['requested_stage_passed'] and lab.installer_stage_passed(step,obj)
                if step=='prepared':
                    assert obj['staged_usb']['files_verified']==44
                else:
                    cap=json.loads((phase/'capacity.json').read_bytes())
                    record['minimum_free']={k:v['data_capacity_bytes']-max(v['peak_used_bytes'])
                                            for k,v in cap.items()}
                    assert record['minimum_free']['0'] >= 32<<20 and record['minimum_free']['2'] >= 8<<20
                    trace=obj['native_installer']
                    assert {'manifest_crc_parent','app_header_md5_ok'} <= trace.keys()
                    assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'} & trace.keys()
                    assert not any(p['overlay_sectors'] for p in obj['internal_partitions'] if p['index']!=0)
            report[phase.name] = record
        original=lab.bound_snapshot(lab.MEDIA,lab.STOCK,lab.OEM/'GD13MY',[],lab.STOCK_PIN)
        before=folders(original.volume)
        del original
        paths=[p for p,_ in entries]
        args=lab.MEDIA,lab.STOCK,lab.OEM/'GD13MY',paths
        stock=audit(*args,check_av=True)
        assert stock['app_members']==119 and stock['fat_views_verified']==2
        restored=bound_snapshot(*args,stock['binding_sha256'])
        after=folders(restored.volume)
        del restored
        report['directory_cluster_deltas']={p:after.get(p,0)-before.get(p,0)
            for p in sorted(before.keys()|after.keys()) if before.get(p)!=after.get(p)}
        report['restored']=stock
        report['rollback_cut']=verify(phases[4],entries[:4],lab.file_hash(phases[4]/'oem.mmc'),entries[4][1])
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    run(sys.argv[1])
