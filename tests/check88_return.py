"""Independent rollback branch on PC. Synthetic readiness is NOT evidence of UI recovery."""
from check88_live import expected, paths
from check88_cycle import (lab, check_step, setup, observe, review, guard, directory,
                           read_disk, snapshot, HOME, SEED, PARTNERS)
from gates46_resume import read_sectors, read_files, AppPartitionOverlay, mount, Partition
from verify_gd13my_oem_media import save_volatile_journal
from gates45_check import baseline
from struct import unpack_from
import json
import sys


def branch(js,files,dest):
    # Only a private copy-on-write simulation; never mount a host volume.
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=AppPartitionOverlay(m,a)
        parts,s=read_sectors(image,js)
        after=s.copy()
        disk=Partition(image,parts[0]['lba'],s)
        with mount(image,parts,after,0,True) as fs:
            assert read_files(fs)==files and not fs.exists('/install.a')
            fs.writebytes('/install.a',b'\x01')
        diff={k:v for k,v in after.items() if v!=disk.sector(k)}
        start=parts[0]['lba'][0]
        root=start+12288
        assert len(diff)==4
        pos=diff[root].index(b'INSTALL A  ')
        assert pos%32==0 and disk.sector(root)[pos] in (0,229)
        assert unpack_from('<I',diff[root],pos+28)[0]==1
        cluster=(unpack_from('<H',diff[root],pos+20)[0]<<16)|unpack_from('<H',diff[root],pos+26)[0]
        fat=start+3072+cluster//128
        field=cluster%128*4
        assert diff[root+cluster-2][:1]==b'\x01'
        for k in (fat,fat+4608):
            assert disk.sector(k)[field:field+4]==bytes(4)
            assert diff[k][:field]+diff[k][field+4:]==disk.sector(k)[:field]+disk.sector(k)[field+4:]
        out=dest/'fixture.bin'
        save_volatile_journal(out,diff)
        return out,lab.file_hash(out)


def run(kind,phase,tag):
    if not __debug__ or phase not in ('install-applied','install-cold') or kind not in PARTNERS:
        raise ValueError('PC rollback branch only')
    assert tag.startswith('return88'+kind) and tag.isascii() and tag.isalnum()
    setup()
    lab.RUN=HOME/tag
    assert lab.RUN.resolve()==lab.RUN
    lab.RUN.mkdir()
    js=paths(kind,phase)
    files=expected(kind)
    stock=review(PARTNERS[kind])
    assert stock=={p:bytes.fromhex(i['sha256']) for p,i in baseline()['stock_app'].items()}
    prior,_=observe([SEED],stock)
    js.append(branch(js,files,lab.RUN))
    _,marker=observe(js,files,True)
    info=dict(kind=kind,phase=phase,synthetic_marker=marker)
    print(info,flush=True)
    for step in ('applied','cold'):
        label='restore-'+step
        lab.phase(label,js,'applied' if step=='applied' else None,directory(PARTNERS[kind]),restore=True)
        data=check_step(lab.RUN/label,js,stock,prior,step)
        with lab.hold(lab.STOCK,lab.MEDIA,js):
            data['raw']=snapshot(read_disk(js),'rollback',stock,files)
        info[label]=data
        (lab.RUN/(label+'.json')).write_text(json.dumps(info,indent=2))
        print('rollback verified',label,data['pin'],flush=True)


if __name__=='__main__':
    run(*sys.argv[1:])
