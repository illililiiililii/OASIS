"""OASIS .061 PC observer test. Temporary regular files on D only. No guest."""
import sys
import json
import tempfile
import subprocess
from pathlib import Path
from oasis_fifo29 import attached, submit, LAB, START, STOCK, PREPARED, read_doc, records, file_hash
from oasis29_empty import BASE, OFFSET, PIN, disk_usage
from oasis29_observer import Observer, recover
from oasis29_shadow import SIZE, simulate, digest
from oasis_restart29 import PINNED
from oasis29_provenance import apply
from audit_gd13my_oem_app import verify_raw_chains

CUT = bytes.fromhex('2771150494fe3933c4a09d9b096e34bf7a0d9b3f1553f0e8c7c40f32f1795ccf')


def restart(folder, expected):
    if folder.resolve()!=folder or folder.parent!=BASE or not folder.name.startswith('capture29-'):
        raise ValueError('wrong scratch folder')
    data=(folder/'before.bin').read_bytes()
    assert digest(data)==CUT
    raw=(folder/'confirmed.bin').read_bytes()
    backup=recover(raw,PINNED,expected)
    # Neither a preimage map nor the clean DiskA is supplied to the worker.
    ok, disk=simulate(data,backup,backup_sha=digest(backup),original_sha=PINNED,source_sha=CUT)
    assert ok and verify_raw_chains(disk,512000)==322418
    print(json.dumps(dict(source=CUT.hex(),tip=expected.hex(),bytes=len(raw),
                          sectors=len(backup)//516,final=digest(disk).hex())))


def exercise(folder):
    trace=LAB/'oem.mmc'
    assert file_hash(STOCK)==PIN and file_hash(PREPARED[0])==PREPARED[1]
    raw=trace.read_bytes()
    assert digest(raw).hex()==read_doc('old')['trace']
    from io import BytesIO
    with STOCK.open('rb') as f:
        f.seek(OFFSET)
        original=f.read()
    scratch=bytearray(original)
    apply(scratch,PREPARED[0])
    with (folder/'receipt.bin').open('x+b') as sink:
        journal=Observer(sink,original,PINNED)
        for j in range(0,SIZE,512):
            if scratch[j:j+512]!=original[j:j+512]:
                journal.confirm(j//512,bytes(scratch[j:j+512]))
        assert journal.count==4
        with attached(PREPARED,checkpoint=journal) as (card,output):
            for n,lba,data in records(BytesIO(raw)):
                if n==3556:
                    # Fail before a real host flush. No volume is filled.
                    from unittest.mock import patch
                    from errno import ENOSPC
                    tip, length = journal.chain,journal.offset
                    prior = dict(card.overlay)
                    written=output.tell()
                    with patch('oasis29_observer.fsync',side_effect=OSError(ENOSPC,'synthetic')):
                        try:
                            submit(card,lba,data,len(data)-4)
                        except OSError as exc:
                            assert exc.errno==ENOSPC
                        else:
                            raise AssertionError('unsafe publication')
                    assert card.overlay==prior and output.tell()==written and journal.chain==tip
                    assert journal.count==3559 and card.write_outcomes['completed']==3555
                    assert not card.read(0x130,4)&card.TC
                    sink.seek(0)
                    full=sink.read()
                    assert len(full)>length
                    try:
                        recover(full,PINNED,tip)
                    except ValueError as e:
                        assert 'tip' in str(e)
                    else:
                        raise AssertionError('unconfirmed tail accepted')
                    # Export only the last confirmed prefix separately. The
                    # failed stream remains untouched until scratch cleanup.
                    with (folder/'confirmed.bin').open('xb') as out:
                        out.write(full[:length])
                    break
                submit(card,lba,data,len(data)-4)
            for sector,chunk in card.overlay.items():
                offset=(sector-START)*512
                assert 0<=offset<SIZE and len(chunk)==512
                scratch[offset:offset+512]=chunk
            assert digest(scratch)==CUT
            with (folder/'before.bin').open('xb') as out:
                out.write(scratch)
    return tip


if __name__=='__main__':
    if not __debug__ or BASE.resolve()!=BASE or BASE.drive.upper()!='D:':
        raise ValueError('local bench only')
    if len(sys.argv)==3:
        restart(Path(sys.argv[1]),bytes.fromhex(sys.argv[2]))
    else:
        assert len(sys.argv)==1 and disk_usage(BASE).free>=10*1024**3
        with tempfile.TemporaryDirectory(prefix='capture29-',dir=BASE) as tmp:
            # Separate process has no oracle state, only the confirmed prefix and cut bytes.
            tip=exercise(Path(tmp))
            assert tip.hex()=='bd267fbf0e6f42807918ca26f5b98618e5230e75597c77cd96d4333767a7614b'
            subprocess.run([sys.executable,__file__,tmp,tip.hex()],check=True)
