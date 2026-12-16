"""OASIS local OEM evidence extraction. Requires the original six observer runs."""
import json
from av11_cold import reference
from oasis26_oem import RUN, ROOT, BACK, TARGET, MANIFEST, file_hash, verify_stage, inspect, DISK_START_LBA
from verify_av9_order import verify
from verify_gd13my_oem_media import installer_stage_passed


def result():
    if not __debug__:
        raise RuntimeError('Assertions required')
    journals=[]
    for name,root,profile in [('install',ROOT,'candidate'), ('restore',BACK,'rollback')]:
        verify_stage(root)
        for step in ('prepared','applied','cold'):
            key=name+'-'+step
            folder=RUN/key
            source=folder/'report.json'
            report=json.loads(source.read_bytes())
            assert report['timer']['block_clock']=='native' and report['write_scope']=='volatile'
            for low,high in report['overlay_lba_ranges']:
                for start,count in ((4098,16),(0x81002,16),(0xcd002,64)):
                    assert high<DISK_START_LBA+start or low>=DISK_START_LBA+start+count
            j=folder/'writes.bin'
            journals.append((j,file_hash(j)))
            out=dict(phase=key,manifest=MANIFEST[root],report=file_hash(source),journal=journals[-1][1],
                     stop=report['stop'],sectors=[p['overlay_sectors'] for p in report['internal_partitions']])
            if step=='cold':
                assert report['usb_storage'] is None and report['stock_menu']['menu_event']
                reference(profile,folder/'oem.png')
                out.update(usb=False,lcd=file_hash(folder/'oem.png'),events=report['stock_menu'])
            else:
                assert report['requested_stage_passed'] and installer_stage_passed(step,report)
                trace=report['native_installer']
                assert int(trace['manifest_crc_parent']['r0'],16)==1
                out['crc']=trace['manifest_crc_parent']
                if step=='prepared':
                    out['usb_verified']=report['staged_usb']['files_verified']
                    assert out['usb_verified']==44
                else:
                    assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'} & trace.keys()
                    assert int(trace['app_header_md5_ok']['r0'],16)==1 and not any(out['sectors'][1:])
                    out['md5']=trace['app_header_md5_ok']
                    order=verify(folder/'oem.allocation.jsonl',root/'archive')
                    out['order']={k:v for k,v in order.items() if k!='large'}
                    cap=json.loads((folder/'capacity.json').read_bytes())
                    out['min_free_bytes']={k:cap[k]['data_capacity_bytes']-max(cap[k]['peak_used_bytes'])
                                           for k in ('0','2')}
                    assert out['min_free_bytes']['0']>=32*2**20 and out['min_free_bytes']['2']>=8*2**20
            if step!='prepared':
                r=inspect(journals,root==BACK)
                assert r==json.loads((RUN/(key+'.json')).read_bytes())
                out.update({k:r[k] for k in ('members','owned','differing','volume_sha256')})
                out.update(rb_breaks=r['resources'][TARGET]['breaks'],fat_equal=True,unowned=0,
                           breaks={k:v['breaks'] for k,v in r['resources'].items() if v['breaks']})
            yield out


if __name__=='__main__':
    for row in result():
        print(json.dumps(row),flush=True)
