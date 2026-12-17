"""Audit the isolated OASIS long CE inventory run. Never authorizes recovery."""
import json
from oasis29_explorer import WORK, PIN, ROM_SHA256, file_hash, bind
from verify_gd13my_oem_media import INVENTORY_MATCH

ROOT=WORK/'oasis29'
MANIFEST='8dac8a6f0370472da2f7566ae53b444f026e7f3379c4c1c8f743671225759a70'
STEPS=(b'Not Exec '+b'\\DiskA\\Application\\UComH_New.EXE(2)',
       b'GD13MY inventory only, unit unknown, HOLD',
       b'GD13MY reader APP verified',
       INVENTORY_MATCH)


def verify(r,raw):
    assert r['stop']=='guest_stopped' and r['rom_sha256']==ROM_SHA256
    assert r['stock_launcher'] and r['compact_diska'] and not r['virtual_recovery_input']
    assert r['serial_capture']['truncated_bytes']==0
    assert r['serial_capture']['retained_bytes']==r['serial_capture']['total_bytes']==len(raw)
    assert not r['disk_write_errors'] and r['first_backing_error'] is None
    assert not any(r[x] for x in ('settings_seed_sectors','update_seed_sectors','recovery_seed_sectors'))
    assert r['write_scope']=='volatile' and r['writable_lbas']==[7997438,8128510]
    assert r['overlay_lba_ranges']==[[i,i] for i in (7997470,7998487,7999505,7999507)]
    assert r['media']['write_outcomes']==dict(started=5,completed=5)
    assert r['staged_usb']['files_verified']==58 and r['staged_usb']['cluster_bytes']==32768
    assert set(r['usb_storage']['scsi'])=={'00','12','25','28'}
    assert r['usb_storage']['scsi']['28']>0  # Command count alone cannot prove complete reads.
    assert all(raw.count(k)==1 for k in STEPS)
    offsets=[raw.index(k) for k in STEPS]
    assert offsets==sorted(offsets) and b'inventory rejected' not in raw and b'inventory resource error' not in raw
    # The stock launch error has a known prefix. Reader messages are whole lines.
    prefix = b'ERROR!!! '
    first_start = offsets[0] - len(prefix)
    assert first_start >= 0 and raw[first_start:offsets[0]] == prefix
    for start, offset, message in zip([first_start, *offsets[1:]], offsets, STEPS):
        assert start == 0 or raw[start-2:start] == b'\r\n'
        end = offset + len(message)
        assert raw[end:end+2] == b'\r\n'
    assert [x['command'] for x in r['ui_commands']]==[
        ['tap',str(x),str(y)] for x,y in [(25,467),(93,317),(190,348),(410,71),(18,12),
                                          (35,34),(110,71),(18,12),(35,34)]]+[['stop']]
    stop=r['ui_commands'][-1]['uart_offset']
    assert offsets[-1]+len(STEPS[-1])+2<=stop<=len(raw)
    return dict(terminal_stop_offset=stop,offsets=offsets,scsi=r['usb_storage']['scsi'],overlay=r['overlay_lba_ranges'],
                inventory=True,restored=False,device=False,installation='HOLD')


def audit(n):
    report=ROOT/f'run{n}.json'
    log=ROOT/f'explorer-{n}/oem.serial.log'
    bundle=ROOT/'clean-inventory'
    assert file_hash(ROOT/'bare29.img')=='0c652fd58ab9e8822fc3749e43fa6e56fc9e1b93dda2b724493252caec972f1f'
    with bind(bundle,MANIFEST) as check:
        assert file_hash(bundle/'USB/CHECK.EXE')==PIN
        result=verify(json.loads(report.read_bytes()),log.read_bytes())
        check()
    return dict(result,case=n,report=file_hash(report),serial=file_hash(log),
                manifest=MANIFEST,reader=PIN)


if __name__=='__main__':
    import sys
    if not __debug__ or len(sys.argv)!=2 or int(sys.argv[1])<13:
        raise RuntimeError('Pass a completed clean trial number')
    print(json.dumps(audit(int(sys.argv[1])),indent=2))
