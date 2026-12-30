"""PC-only bounds for .061 enhanced AV99. No device or filesystem admission."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from elftools.elf.elffile import ELFFile
from check98_fit import DOC, reserve
from check99_atlas import PROBE, CODE, PIN99


def occupied(code):
    with TemporaryDirectory() as tmp:
        image = Path(tmp)/'probe.elf'
        include = Path(__file__).resolve().parents[1]/'src/ce/experiments'
        subprocess.run([os.environ['GD13MY_HOME_CC'],'-Os','-Wall','-Werror',
                        '-mcpu=cortex-a8','-marm','-mfloat-abi=soft','-ffreestanding',
                        '-nostdlib','-Wl,-Ttext=0x10000,-e,probe','-I',str(include),
                        '-std=c99','-x','c','-','-o',str(image)],input=code.encode(),check=True)
        with image.open('rb') as f:
            elf = ELFFile(f)
            parts = {s.name:s.data() for s in elf.iter_sections()
                     if s['sh_flags'] & 2 and s['sh_type'] != 'SHT_NOBITS'}
            assert elf.header.e_machine == 'EM_ARM' and parts['.text']
            return {k:len(v) for k,v in parts.items()}


def margin(pack,text,extra):
    if not __debug__ or any(type(v) != int or v < 0 for v in (pack,text,extra)) or min(pack,text) == 0:
        raise ValueError('positive byte counts and nonnegative additional cluster budget required')
    # Separate cluster rounding. Extra is a charge, never credit for early deletion.
    return [n-(text+511)//512-extra for n in reserve(pack)['headroom']['enhanced']]


def simulate():
    report = json.loads((DOC/'oasis91/rear99-linked.json').read_bytes())
    header = Path(__file__).resolve().parents[1]/'src/ce/experiments/atlas98.h'
    assert sha256(header.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == report['header']
    assert report['pack'] == PIN99 and report['images'] == 646
    output = {}
    for name,code in (('original',CODE),('linked',PROBE)):
        size = report[name]['bytes']
        assert reserve(size) == report[name]
        parts = occupied(code)
        amount = sum(parts.values())
        baseline = margin(size,amount,0)
        charges = sorted({0,1,8,16,32,max(0,min(baseline)),max(0,min(baseline)+1)})
        rows = {n:margin(size,amount,n) for n in charges}
        assert all(min(row) == min(baseline)-n for n,row in rows.items())
        output[name] = dict(allocated_sections=parts,probe_bytes=amount,pack=size,clusters=(size+511)//512,
                            extra_clusters_vs_headroom=rows)
    return dict(physical=False,admission=False,model='GNU A32 isolated sections plus pack, no CE integration',
                profiles=output)


if __name__ == '__main__':
    print(json.dumps(simulate(),indent=2))
