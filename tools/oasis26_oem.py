"""OASIS retained-RB disposable OEM cycle. Only writes local scratch journals."""
import json
import os
from pathlib import Path
import subprocess
import sys
from shutil import disk_usage
from contextlib import nullcontext
from av11_bind import bind, read_share
from oasis29_admission import check, hold
from av11_cold import reference
from av10_gate import STOCK_PIN, bound_snapshot, disk_partition_ranges, read_update_journal
from av10_keep import hashes, load
from av13_space import assess_pair
from av9_inventory import snapshot
from oasis26_package import ROOT, TARGET, WORK, LAB, OEM
from stage_gd13my_media import verify_copy, digest as file_hash
from verify_gd13my_oem_media import DISK_START_LBA, installer_stage_passed

BUILD=Path('D:/gd13my-h264-neon/build')
STOCK=Path('C:/Users/Admin/astra27/geometry/stock-guarded.img')
MEDIA=BUILD/'recovery/media/gd13my-media-v2.img'
NAV=BUILD/'gd13my-final-recovery/stock-GDdNavi.exe'
CLOCK=BUILD/'gd13my-block-clock.dll'
REPLAY=WORK/'rc5/run/approved-update-replay.json'
RESTORE_UI=WORK/'rc5/restore-ui.json'
BACK=WORK/'accel10/RETURN-FOUR-NOT-FOR-USB'
OPS=WORK.parent/'Ops/oem-observe.py'
RUN=LAB/'cycle'
MANIFEST={ROOT:'ce652a2ad5b8d085eb69ffb69071ba448f0b0d7002e0e839adbdd1b709000e74',
          BACK:'e5ab4578c99d91d520b8dbdc0301c576b8a456bd44e8ab6f0291dd8523e54167'}


def verify_stage(root):
    assert file_hash(root/'manifest.json')==MANIFEST[root]
    assert verify_copy(root/'USB',json.loads((root/'manifest.json').read_bytes())['files'])==44


def inspect(journals, restored=False, *, candidate=None, archive_pins=None):
    assert file_hash(STOCK)=='a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    from hashlib import sha256
    base=bound_snapshot(MEDIA,STOCK,OEM/'GD13MY',[],STOCK_PIN)
    official={p:bytes.fromhex(h) for p,h in hashes(base.payloads).items()}
    if candidate is not None:
        pair=load(candidate)
        assert tuple(sha256(b).hexdigest() for b in pair)==archive_pins
    if not journals:
        pins=('55af8655ee58060b3a3607353f09975421bef0dadd6464839e343f5a4a132f07',
              'a33ae79f6fca9b976071b0c80a2cbd94c10ea94eab677394caa5cf802a4b94d9')
        preflight=assess_pair(base,load(ROOT/'archive'),pins) if candidate is None else assess_pair(base,pair,archive_pins)
        assert not preflight['conditions'][0]['reject']
        print('Capacity',json.dumps(preflight),flush=True)
    assert len(official)==119
    if candidate is None:
        installed=(ROOT/'installed.json').read_bytes()
        assert sha256(installed).hexdigest()=='3362c4dad367621d6e2695a72eb30effd435f1427bdee436a86820ce830bfa92'
        expected={p:bytes.fromhex(h) for p,h in json.loads(installed).items()}
    else:
        expected={p:bytes.fromhex(h) for p,h in hashes(pair).items()}
        assert TARGET not in expected
        expected[TARGET]=official[TARGET]
        del pair
    assert len(expected)==123 and expected[TARGET]==official[TARGET]
    with STOCK.open('rb') as f:
        parts=disk_partition_ranges(f.read(512))
    first,last=parts[0]['lba']
    assert first==DISK_START_LBA+2048 and last-first+1==524288
    volume=bytearray(base.volume)
    del base
    rb=snapshot(volume,'initial',official,expected)['resources'][TARGET]
    assert rb['first']==14812 and rb['contiguous']
    for path,pin in journals:
        assert file_hash(path)==pin
        entries=read_update_journal(path,parts)
        for lba,sector in entries.items():
            assert not 160216<=lba<160216+152767
            if first<=lba<=last:
                start=(lba-first)*512
                volume[start:start+512]=sector
        assert file_hash(path)==pin
        del entries
    label='apply' if journals and not restored else 'initial'
    result=snapshot(volume,label,official,expected)
    assert result['resources'][TARGET]==rb
    return result


def phase(name, journals, stage, root, *, ordered=False, restore=None):
    if not __debug__ or disk_usage(WORK).free<=10*1024**3:
        raise RuntimeError('Require assertions and free workspace')
    # A rejected seed must not even reach the guest process. Keep the same
    # opened objects protected while the child reopens their pinned paths.
    with hold(STOCK,MEDIA,journals) as before:
        j=_run_phase(name,journals,stage,root,ordered=ordered or stage=='applied',restore=restore)
        with read_share(j):
            result=(j,file_hash(j))
            after=check(STOCK,[*journals,result])
            print('Validated DiskA budget',name,before,after,flush=True)
            journals.append(result)
            print(name,result[1],flush=True)


# The launcher, transport, and journal validator must agree on which
# revisions support a second complete virtual menu cycle.
A011_REPEAT=('A011-R4','A011-R5','A011-R6','A011-R7','A011-R8','A011-R9','A011-R10','A011-R11','A011-R12','A011-R13','A011-R14')


def a011_runs():
    first=('A011-R1','A011-R2','A011-R3')+A011_REPEAT
    return {WORK/f'astra88/{version}-{edition}-{cycle}':(version,edition)
            for cycle,versions in (('cycle1',first),('cycle2',A011_REPEAT))
            for version in versions for edition in ('base','enhanced')}


def _run_phase(name,journals,stage,root,*,ordered,restore):
    if restore is None:
        restore=root==BACK
    folder=RUN/name
    command=[sys.executable]
    profile={WORK/'astra88/enhanced89selectW':(1988,128,1048576),
             WORK/'astra88/enhanced89firstW':(1988,128,1048576),
             WORK/'astra88/enhanced89slimW':(1760,127,245760)}.get(RUN)
    runs=a011_runs()
    side93=RUN in (WORK/'astra88/A011-R15-enhanced-cycle1',WORK/'astra88/A011-R15-enhanced-cycle2')
    if side93:
        runs[RUN]=('A011-R15','enhanced')
    if RUN in (WORK/'astra88/A011-R17-enhanced-cycle1',WORK/'astra88/A011-R17-enhanced-cycle2'):
        side93=True
        runs[RUN]=('A011-R17','enhanced')
    if RUN==WORK/'astra88/A011-R16-enhanced-cycle1':
        side93=True
        runs[RUN]=('A011-R16','enhanced')
    if RUN==WORK/'astra88/A011-R17P-enhanced-cycle1':
        if restore:raise ValueError('R17P install only')
        side93=True
        runs[RUN]=('A011-R17P','enhanced')
    a011=RUN in runs
    if RUN.name.startswith('A011-') and not a011:
        raise ValueError('unrecognized virtual A011 destination')
    if a011:
        revision,edition=runs[RUN]
        enhanced=edition=='enhanced'
        up=f'{revision}-{edition}-PC-HOLD'
        back='A010-select12pc-PC-HOLD' if enhanced else 'A010-factory6pc-PC-HOLD'
        if side93:back=f'{revision}-restore11-PC-HOLD'
        assert RUN.resolve()==RUN and root==WORK/'astra88'/(back if restore else up)
        assert name==('restore-' if restore else 'install-')+(stage or 'cold')
        if RUN.name.endswith('-cycle2'):
            from check_a011_lineage import check_inputs
            check_inputs(RUN,edition,revision,name,journals)
    folder.mkdir()
    if stage:
        if a011 and (stage=='prepared' or restore):
            assert ordered==(stage=='applied')
            command+=['-m','check_a011_transport']
        elif stage=='prepared' and profile:
            assert not ordered and RUN.resolve()==RUN
            command+=['-m','check89_window_oem']
        elif stage=='applied' and root in (WORK/'astra88/A010-factory6pc-PC-HOLD',
                                         WORK/'astra88/A010-select12pc-PC-HOLD'):
            assert ordered and name=='restore-applied' and restore
            command+=['-m','check89_release_trace']
        else:
            command+=['tools/oasis27_trace.py' if ordered else 'tools/av9_observe.py']
    else:
        profile,ref=('candidate','cold11') if not restore else ('rollback','coldfour')
        menu=WORK/'accel10'/ref/'oem.png'
        if root==WORK/'astra88/A010-factory12pc-PC-HOLD' or (a011 and not restore and not enhanced):
            assert not restore and name=='install-cold'
            profile='factory89'
            menu=Path('docs/research/gd13my-hardware-acceleration/oasis89/menu-factory89.png')
            reference(profile,menu)
        if RUN==WORK/'astra88/A011-R13-enhanced-cycle2' or (a011 and revision in ('A011-R14','A011-R15','A011-R16','A011-R17','A011-R17P')):
            command+=['-m','check_a011_cold_settle',profile,menu]
        else:
            command+=['tools/av11_cold.py',profile,menu]
    command += [OPS,'--media',MEDIA,'--stock-launcher','--calibrate','--micom-stock-dir',OEM/'GD13MY',
                '--volatile-writes','--disk',STOCK,'--frame',folder/'oem.png']
    for j,pin in journals:
        assert file_hash(j)==pin
        command+=['--update-journal',j]
    if stage:
        command+=['--usb-disk',BUILD/'oem-full-execution/stock-usb.img','--staged-usb',root,
                  '--staged-usb-32k','--trace-ucomh','--trace-installer',OEM/'install.exe','--stop-after',stage]
    else:
        command+=['--without-usb']
    if stage=='prepared':
        command+=['--attach-after-registration','--ui-replay',RESTORE_UI if restore else REPLAY]
    if stage=='applied':
        command+=['--boot-clock-mhz',32]
    else:
        command+=['--boot-clock-mhz',4.5,'--assist-navigation','--software-gl-app',NAV]
    j=folder/'writes.bin'
    # Host watchdog only. Full 44-file scans can exceed 50 min with a live
    # phone viewer. Keep guest clock, command replay and pass criteria fixed.
    watchdog=3600 if side93 and stage=='prepared' else 3000 if stage else 1200
    command+=['--seconds',watchdog,'--ram-journal',j]
    print('Start',name,flush=True)
    guard=bind(root,MANIFEST[root]) if stage else nullcontext()
    with guard,(folder/'report.json').open('xb') as out,(folder/'stderr.log').open('xb') as err:
        subprocess.run(list(map(str,command)),stdout=out,stderr=err,check=True)
    report=json.loads((folder/'report.json').read_bytes())
    assert report['timer']['block_clock']=='native'
    for low,high in report['overlay_lba_ranges']:
        for start,count in ((4098,16),(0x81002,16),(0xcd002,64)):
            assert high<DISK_START_LBA+start or low>=DISK_START_LBA+start+count
    if stage:
        assert installer_stage_passed(stage,report) and report['requested_stage_passed']
        if stage=='prepared':
            assert report['staged_usb']['files_verified']==44
            if a011:
                window=report['usb_storage']['window89']
                assert window['n'] and window['total']
            if profile:
                window=report['usb_storage']['window89']
                assert window['n'] and window['total']
                if not restore:
                    ref=window['reference']
                    assert ref['ranges']==128 and (ref['at'],ref['complete'],ref['last_seen'])==profile
        else:
            if side93 and restore:
                from oasis_a011_release import require_side93
                require_side93(json.loads((folder/'release.json').read_bytes())['events'])
            if root in (WORK/'astra88/A010-factory6pc-PC-HOLD',WORK/'astra88/A010-select12pc-PC-HOLD'):
                released=json.loads((folder/'release.json').read_bytes())
                expected_clusters=5687
                if a011:
                    from oasis_a011_release import require_chains,expected_total
                    require_chains(revision,released['events'])
                    expected_clusters=expected_total(revision)
                assert sum(e['clusters'] for e in released['events'].values())==expected_clusters
            trace=report['native_installer']
            assert {'manifest_crc_parent','app_header_md5_ok'}<=trace.keys()
            assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'} & trace.keys()
            assert not any(p['overlay_sectors'] for p in report['internal_partitions'] if p['index']!=0)
            cap=json.loads((folder/'capacity.json').read_bytes())
            for k,minimum in (('0',32),('2',8)):
                assert cap[k]['data_capacity_bytes']-max(cap[k]['peak_used_bytes'])>=minimum*2**20
    else:
        reference(profile,folder/'oem.png')
        if RUN==WORK/'astra88/A011-R13-enhanced-cycle2' or (a011 and revision in ('A011-R14','A011-R15','A011-R16','A011-R17','A011-R17P')):
            from check_a011_cold_settle import validate
            validate(report['stock_menu'])
        assert report['usb_storage'] is None and report['stock_menu'].get('menu_rendered')
    return j


def main():
    if not __debug__ or RUN.resolve()!=RUN:
        raise ValueError('Requires assertions and fixed workspace')
    assert file_hash(CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    assert file_hash(REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    assert file_hash(RESTORE_UI)=='9ea90acc2516045740071487acda4f0ddc8c6a5b469861d81bf96c3c49632ad9'
    os.environ.update(GD13MY_CLOCK_DLL=str(CLOCK),GD13MY_OBSERVE_ROOT_STORE='1',
                      GD13MY_LOCAL_ROM=str(BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'))
    if sys.argv[1:]==['--resume-recorded-install']:
        # Original observer timed out looking for the stock-only menu on the modified UI.
        cold=RUN/'install-cold'
        report=json.loads((cold/'report.json').read_bytes())
        assert report['usb_storage'] is None and report['stock_menu']['menu_event']
        assert report['stop']=='time_limit' and report['timer']['block_clock']=='native'
        reference('candidate',cold/'oem.png')
        journals=[(RUN/('install-'+stage)/'writes.bin', pin) for stage,pin in [
            ('prepared','8a99dcb6caec5bf901407a4436be82b3089b4031a43fdb22a0b53aad0fb95d64'),
            ('applied','0d3e3e55512ad892a6ac8b9d7522233d395feb4891d0ee23c66214f1a7491409'),
            ('cold','4849cb2b289bf53962ac89cf2568f5ebe4c638c3be9aa3cabdbe73bf3be428c5')]]
        verify_stage(ROOT)
        result=inspect(journals)
        (RUN/'install-cold.json').write_text(json.dumps(result,indent=2))
        print('Validated recorded candidate',result['members'],flush=True)
        jobs=[('restore',BACK)]
    elif not sys.argv[1:]:
        RUN.mkdir()
        journals=[]
        print('Stock',inspect([])['members'],flush=True)
        jobs=[('install',ROOT),('restore',BACK)]
    else:
        raise ValueError('Unexpected run mode')
    for name,root in jobs:
        verify_stage(root)
        for step in ('prepared','applied','cold'):
            key=name+'-'+step
            phase(key,journals,None if step=='cold' else step,root)
            if step!='prepared':
                result=inspect(journals,root==BACK)
                (RUN/(key+'.json')).write_text(json.dumps(result,indent=2))
                print(key,result['members'],result['owned'],flush=True)
        verify_stage(root)


if __name__=='__main__':
    main()
