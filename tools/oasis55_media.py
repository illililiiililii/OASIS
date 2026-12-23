"""Ephemeral, empty FAT32 USB for the settings PC test. No host device API."""
from struct import pack_into
from pyfatfs.PyFat import PyFat
from pyfatfs.PyFatFS import PyFatFS
from gates43_guest import Scratch


def exercise(card,output,work,run,*,enhanced=False,footer=False):
    path=work/'blank55.img'
    offset=1024*1024
    size=48*1024*1024
    sector=bytearray(512)
    pack_into('<B3sB3sII',sector,446,0,b'\xfe\xff\xff',12,b'\xfe\xff\xff',offset//512,size//512)
    sector[-2:]=b'\x55\xaa'
    with path.open('xb') as f:
        f.write(sector)
        f.truncate(offset+size)
    fmt=PyFat(offset=offset)
    fmt.mkfs(str(path),PyFat.FAT_TYPE_FAT32,size=size,label='OASIS')
    fmt.close()
    with PyFatFS(str(path),offset=offset,preserve_case=True) as fs:
        fs.makedir('OASIS')
        assert fs.listdir('/')==['OASIS'] and not fs.listdir('/OASIS')
    with path.open('rb') as f:
        medium=Scratch(f)
        medium.folder=output
        run(card,output,medium=medium)
    # Apply only virtual WRITE10 blocks to the ephemeral image for independent checking.
    with path.open('r+b') as f:
        for lba,block in medium.overlay.items():
            assert 0<=lba<medium.blocks and len(block)==512
            f.seek(lba*512)
            f.write(block)
    with PyFatFS(str(path),offset=offset,read_only=True) as fs:
        import zlib
        data=fs.readbytes('/OASIS/settings.bin')
        assert len(data)==24 and data[:11]==b'OASISGD13'+bytes((2 if footer else 1,24))
        assert data[19]==0 and data[18] in ((1,2) if footer else (0,))
        if footer:
            from oasis62_backup import preview
            assert len(preview(data))==8
            print('footer index',data[18]-1)
        assert max(data[11:15])<=1
        if enhanced:
            assert data[15]<=2 and data[16] in (20,40,60,80) and data[17]<=1
            print('preview preferences', list(data[15:18]))
        else:
            assert data[15:20]==bytes(5)
        assert zlib.crc32(data[:20])==int.from_bytes(data[20:],'little')
        print('verified settings record',list(data[11:15]),'USB blocks',len(medium.overlay))
