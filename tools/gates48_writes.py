"""Independent .061 paired trace. Observe only the emulator's volatile DiskA3 dictionary."""
from hashlib import sha256
import json
from unicorn.arm_const import UC_ARM_REG_PC


def instrument(run,card,folder):
    class Trace(dict):
        def __setitem__(self,lba,raw):
            assert 7997438<=lba<=8128509 and len(raw)==512
            record=dict(tick=run.clock_ticks(),lba=lba,digest=sha256(raw).hexdigest(),
                        pc=hex(run.cpu.reg_read(UC_ARM_REG_PC)))
            with (folder/'sectors.jsonl').open('a') as f:
                print(json.dumps(record),file=f)
            return super().__setitem__(lba,raw)
    assert not card.overlay
    card.overlay=Trace()


def compare():
    from gates43_guest import bench,MEDIA,WORK
    from oasis32_view import Partition,PyFatBytesIOFS
    from struct import unpack_from
    root=WORK/'astra48'
    bounds=(7997438,8128509)
    entry=json.loads((root/'probe/native.jsonl').read_bytes())
    assert entry['checkpoint']=='gate0_probe'
    out={'entry':entry['ticks']}
    previous=None
    for label in ('control','probe'):
        folder=root/label
        writes=[json.loads(line) for line in (folder/'sectors.jsonl').read_bytes().splitlines()]
        sectors=bench.read_partition_journal(folder/'settings.bin',*bounds)
        assert len(writes)==5 and len(sectors)==4 and max(e['tick'] for e in writes)<entry['ticks']
        serial=(folder/'oem.serial.log').read_bytes()
        assert b'Run Touch_Calib.EXE' in serial and b'Calib file write BuffLen = 78' in serial
        assert (folder/'native.jsonl').exists()==(label=='probe')
        assert bool(list(folder.glob('*.usb')))==(label=='probe')
        if label=='probe':
            assert (folder/'4000.usb').read_bytes().endswith(b'\r\n')
            assert b'END PARTIAL' in (folder/'4000.usb').read_bytes()
        signature=[(s['lba'],s['digest'],s['pc']) for s in writes]
        if previous is not None:assert previous==(signature,sectors)
        previous=(signature,sectors)
        out[label]=dict(trace=writes,journal=sha256((folder/'settings.bin').read_bytes()).hexdigest())
    with MEDIA.open('rb') as m:
        def before(lba):
            m.seek((lba-bench.DISK_START_LBA)*512)
            return m.read(512)
        start=bounds[0]
        bpb=before(start)
        assert unpack_from('<HBHB',bpb,11)==(512,1,32,2) and unpack_from('<I',bpb,36)==(1017,)
        fat=start+32
        directory=fat+2*1017+1
        data=directory+2
        assert sorted(sectors)==[fat,fat+1017,directory,data]
        for lba in (fat,fat+1017):
            old=bytearray(before(lba))
            assert old[20:24]==bytes(4)
            old[20:24]=bytes.fromhex('ffffff0f')
            assert sectors[lba]==old
        old=bytearray(before(directory))
        assert old[64:128]==bytes(64)
        old[64:128]=sectors[directory][64:128]
        assert sectors[directory]==old and old[96:107]==b'CALIB   CGF'
        assert unpack_from('<HI',old,122)==(5,82)
        assert before(data)==bytes(512) and not any(sectors[data][82:])
        path='/System/calib.cgf'
        with PyFatBytesIOFS(Partition(m,bounds,{})) as fs:
            assert not fs.exists(path)
        with PyFatBytesIOFS(Partition(m,bounds,sectors)) as fs:
            raw=fs.readbytes(path)
            assert raw==sectors[data][:82] and int.from_bytes(raw[:4],'little')==78
            assert raw[4:].decode('utf-16le').strip('\0 ')== '400,240 160,96 160,384 640,384 640,96'
        out.update(path=path,bytes=len(raw),fat=[fat,fat+1017],directory=directory,data=data)
    return out


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(compare(),indent=2))
