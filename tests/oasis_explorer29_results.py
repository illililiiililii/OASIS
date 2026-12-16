"""Verify read-only guest evidence for OASIS manual diagnostics."""
import json
from pathlib import Path
from oasis29_explorer import PIN, ROM_SHA256, WORK, file_hash
from audit_gd13my_oem_app import verify_raw_chains

ROOT=WORK/'oasis29'


def check(n):
    folder=ROOT/f'explorer-{n}'
    report=ROOT/f'run{n}.json'
    r=json.loads(report.read_bytes())
    log=folder/'oem.serial.log'
    lines=log.read_bytes().splitlines()
    assert r['stop']=='guest_stopped' and r['rom_sha256']==ROM_SHA256
    assert r['disk_write_errors']==0
    writes=r['media']
    if n in (8,9):
        assert r['write_scope']=='volatile' and r['writable_lbas']==[7997438,8128510]
        assert r['overlay_lba_ranges']==[[i,i] for i in (7997470,7998487,7999505,7999507)]
        assert writes['write_outcomes']==dict(started=5,completed=5)
        assert writes['recent_sector_writes']==[[24,x,1,'started'] for x in
                                               (7999505,7999507,7999505,7997470,7998487)]
    else:
        assert r['write_scope']=='read-only' and not r['overlay_lba_ranges']
        expected={'protected_or_unsupported':1} if n in (5,6,10) else {}
        assert writes['write_outcomes']==expected
        if expected:
            assert writes['recent_sector_writes']==[[24,7999505,None,'protected_or_unsupported']]
    assert r['stock_launcher'] and not r['virtual_recovery_input']
    assert r['staged_usb']['files_verified']==58 and r['staged_usb']['cluster_bytes']==32768
    assert r['ui_commands'][-1]['command']==['stop']
    idx=[i for i,v in enumerate(lines) if b'Not Exec' in v and b'UComH_New.EXE(2)' in v]
    start=[i for i,v in enumerate(lines) if b'inventory only, unit unknown' in v]
    denied=[i for i,v in enumerate(lines) if b'rejected during content scan' in v]
    hold=[i for i,v in enumerate(lines) if b'inventory rejected, HOLD' in v]
    assert len(idx)==1
    if n in (5,6,10):
        assert not (start or denied or hold)
    else:
        assert len(start)==len(denied)==len(hold)==2
        assert idx[0]<start[0]<denied[0]<hold[0]<start[1]<denied[1]<hold[1]
    assert not any(b'57 files match' in line for line in lines)
    bundle=ROOT/'explorer-2'
    assert file_hash(bundle/'manifest.json')=='464f8dd7b1e19c9a50db98142b66486dd1efe4b91162153740bffbb5ac088a46'
    assert file_hash(bundle/'USB/CHECK.EXE')==PIN
    output=dict(case=n,report=file_hash(report),serial=file_hash(log),reader=PIN,
                lines=[[i+1,lines[i].decode('ascii')] for i in sorted(idx+start+denied+hold)],
                staged=r['staged_usb'],write_scope=r['write_scope'],force=r['virtual_recovery_input'],
                actions=r['ui_commands'],automatic=False,installation=False)
    output.update(writes=writes['recent_sector_writes'],changed=r['overlay_lba_ranges'])
    if n>=5:
        assert r['compact_diska']
        disk=ROOT/'bare29.img'
        assert file_hash(disk)=='0c652fd58ab9e8822fc3749e43fa6e56fc9e1b93dda2b724493252caec972f1f'
        with disk.open('rb') as source:
            source.seek(2048*512)
            assert verify_raw_chains(source.read(),512000)==1
        output['empty_disk']=file_hash(disk)
    if n==10:
        rows=[json.loads(x) for x in (folder/'controller.jsonl').read_bytes().splitlines()]
        regs=dict(csre='0x0',arg=hex(7999505),rsp='0x4000900',stat='0x1',
                  ie='0x10330033',ise='0x10330033')
        assert len(rows)==48 and all(x['regs']==regs for x in rows)
        assert rows[0]==dict(op='write',offset='0x10c',value='0x18220022',regs=regs)
        assert all(x['op']=='read' and x['offset'] in ('0x110','0x130') for x in rows[1:])
        output['controller']=dict(regs=regs,response_reads=[i for i,x in enumerate(rows)
                                                          if x['offset']=='0x110'],
                                  total=len(rows),sha256=file_hash(folder/'controller.jsonl'))
    return output


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps([check(i) for i in (3,4,5,6,8,9,10)],indent=2))
