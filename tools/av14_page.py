"""Map the controller read to the pinned retained image, never an actual card."""
from pathlib import Path
from hashlib import sha256
import pefile
from pyfatfs.PyFatFS import PyFatFS
from av10_gate import IMAGE
from av14_repeat import PAGE, PIN, DISK_START_LBA


def page(image):
    with image.open('rb') as f:
        if sha256(f.read()).hexdigest()!=IMAGE:
            raise ValueError('Not the retained lab base')
        f.seek(1048576)
        b=f.read(512)
        if b[13]!=1 or b[16]!=2:
            raise ValueError('Wrong geometry')
        origin=DISK_START_LBA+2048+int.from_bytes(b[14:16],'little')+2*int.from_bytes(b[36:40],'little')
        f.seek((PAGE-DISK_START_LBA)*512)
        data=f.read(4096)
    if sha256(data).hexdigest()!=PIN:
        raise ValueError('Read range mismatch')
    with PyFatFS(str(image),offset=1048576,read_only=True) as fs:
        name='/Application/uComH_New.exe'
        seq=list(fs.fs.get_cluster_chain(fs._get_dir_entry(name).get_cluster()))
        first=PAGE-origin+2
        i=seq.index(first)
        if seq[i:i+8]!=list(range(first,first+8)):
            raise ValueError('Noncontiguous range')
        binary=fs.readbytes(name)
    if binary[i*512:i*512+4096]!=data:
        raise ValueError('File differs')
    with pefile.PE(data=binary) as pe:
        s=pe.get_section_by_offset(i*512)
        if not s or pe.get_section_by_offset(i*512+4095)!=s:
            raise ValueError('Unexpected PE extent')
        return (name,sha256(binary).hexdigest(),hex(i*512),s.Name.rstrip(bytes(1)).decode(),
                hex(pe.OPTIONAL_HEADER.ImageBase+pe.get_rva_from_offset(i*512)))


if __name__=='__main__':
    print(page(Path('../Workspace/accel10/retained-test-only.img')))
