"""Re-read the actual installed ARM PE files instead of testing the build directory."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import pefile
from check88_live import paths, read_sectors, mount, v
from oasis88_package import lab, OWNED, PARTNERS, HOME, DOC
from oasis88_field import reference


def installed(kind):
    receipts=paths(kind,'install-cold')
    manifest=reference(kind)
    with lab.hold(lab.STOCK,lab.MEDIA,receipts),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=v.AppPartitionOverlay(m,a)
        parts,data=read_sectors(image,receipts)
        with mount(image,parts,data,0) as fs:
            names=[n for n in fs.walk.files() if n.casefold() in OWNED]
            assert len(names)==len(OWNED) and {n.casefold() for n in names}==OWNED
            actual={Path(n.casefold()).name:fs.readbytes(n) for n in sorted(names)}
            for p in OWNED:
                b=actual[Path(p).name]
                assert manifest[p]==dict(bytes=len(b),sha256=sha256(b).hexdigest())
    return actual


def report():
    if not __debug__: raise RuntimeError('assertions required')
    common=installed('base')
    assert len(common)==6 and common==installed('enhanced')
    exports=Path(os.environ['GD13MY_HOME_EXPORTS']).read_bytes()
    rom=json.loads(exports)['modules']
    facts={}
    for name,b in common.items():
        with pefile.PE(data=b) as pe:
            assert pe.FILE_HEADER.Machine==450 and pe.OPTIONAL_HEADER.Subsystem==9
            imports={}
            for dep in pe.DIRECTORY_ENTRY_IMPORT:
                key=dep.dll.decode('ascii').lower()
                table=rom[key]['exports']
                for e in dep.imports:
                    if e.name:
                        assert any(x.get('name')==e.name.decode('ascii') for x in table)
                    else:
                        assert any(x['ordinal']==e.ordinal for x in table)
                imports[key]=len(dep.imports)
            facts[name]=dict(bytes=len(b),mapped=pe.OPTIONAL_HEADER.SizeOfImage,
                             sha256=sha256(b).hexdigest(),imports=imports,
                             exports=sorted(x.name.decode() for x in pe.DIRECTORY_ENTRY_EXPORT.symbols)
                             if hasattr(pe,'DIRECTORY_ENTRY_EXPORT') else [])
    for dll,names in [('i30lc50.dll',['start50','step50','stop50','used50']),
                      ('i30sf9.dll',['decoder_open','decoder_step','decoder_close'])]:
        for token in ['\\DiskA\\Application\\NAVI\\'+dll,*names]:
            assert (token+'\0').encode('utf-16le') in common['i30usb.dll'],token
        assert set(names)<=set(facts[dll]['exports'])
    from oasis50_compare import main
    output=StringIO()
    with TemporaryDirectory(dir=HOME) as scratch,redirect_stdout(output):
        p=Path(scratch)/'i30lc50.dll'
        p.write_bytes(common[p.name])
        main(p)
    rows=output.getvalue().splitlines()
    for row in rows:print(row)
    assert len(rows)==3 and rows[-1].split()[-1]=='0'
    aac={}
    for i,key in enumerate(('ADTS','raw')):
        parts=rows[i].split()
        assert parts[0]==key and parts[2]=='ms/AU' and parts[4]=='max,mean'
        aac[key]=dict(access_units=int(parts[1]),host_ms_per_au=float(parts[3]),
                      max_lsb=int(parts[5]),heap_peak=int(parts[-1]))
    return dict(exports_reference=sha256(exports).hexdigest(),common=facts,
                image_size_sum=sum(i['mapped'] for i in facts.values()),
                synthetic_aac=aac,residual_commit=0,
                limits='Static imports, codec symbol names and ARM AAC with memory doubles. Not a phone session.')


if __name__=='__main__':
    evidence=report()
    dest=DOC/'oasis88/modules.json'
    if dest.exists():
        old=json.loads(dest.read_bytes())
        # Timings depend on host load. Preserve the first run and compare all other fields.
        for item in (evidence,old):
            for row in item['synthetic_aac'].values():
                assert row.pop('host_ms_per_au')>0
        assert old==evidence
    else:
        with dest.open('xb') as out:
            out.write((json.dumps(evidence,indent=2)+'\n').encode())
