"""OASIS isolated WinCE Explorer diagnostic. No root installer or auto launch."""
from pathlib import Path
import json
import sys
from hashlib import sha256
from shutil import disk_usage, copyfile
from av11_bind import bind, read_share
from oasis26_oem import WORK, BUILD, CLOCK, file_hash, OEM
from gd13my_recovery_preflight import ROM_SHA256
import verify_gd13my_oem_media as bench

PIN='c69ed84892192b367690d56079bdee9bfcbe4d59a3c3c2048f95e3643360e6cb'
DISK='564a4a264954fafc46c22c53472a1a4641b7619dbd97cebe01c3eae9db73b042'


def observe_rejection(folder):
    """One disposable process. Sample the controller, never alter the guest reply."""
    from gd13my_mmio import ReadOnlyHsMmc as Card
    read,write=Card.read,Card.write
    log=folder/'controller.jsonl'
    samples=0
    active=False

    def record(card,op,offset,value):
        nonlocal samples
        if samples>=48:
            return
        samples+=1
        row=dict(op=op,offset=hex(offset),value=hex(value),
                 regs={key:hex(read(card,address,4)) for key,address in
                       [('csre',36),('arg',264),('rsp',272),('stat',304),('ie',308),('ise',312)]})
        with log.open('a') as out:
            print(json.dumps(row),file=out)

    def watch_write(card,offset,size,value):
        nonlocal active
        write(card,offset,size,value)
        if offset==0x10c and value>>24&63 in (24,25):
            active=True
        if active and offset in (0x10c,0x130,0x134,0x138,0x12c,36):
            record(card,'write',offset,value)

    def watch_read(card,offset,size):
        value=read(card,offset,size)
        if active and offset in (0x110,0x130,0x124):
            record(card,'read',offset,value)
        return value

    Card.read,Card.write=watch_read,watch_write


def run():
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isdecimal() or disk_usage(WORK).free < 10*1024**3:
        raise ValueError('Fresh local numeric trial only')
    folder=WORK/'oasis29'/('explorer-'+sys.argv[1])
    if folder.resolve()!=folder:
        raise ValueError('Invalid work location')
    if folder.exists():
        raise FileExistsError(folder)
    bundle=WORK/'oasis29'/'explorer-2' if int(sys.argv[1])>2 else folder
    positive=int(sys.argv[1])>=11
    if positive:
        bundle=WORK/'oasis29/clean-inventory'
    if bundle!=folder:
        folder.mkdir()
    tree=bundle/'USB'
    manifest=bundle/'manifest.json'
    if positive or bundle==folder:
        create=not bundle.exists()
        if create:
            tree.mkdir(parents=True)
        exe=tree/'CHECK.EXE'
        if create:
            copyfile(WORK/'oasis29/reader/ce-inventory.exe',exe)
        assert file_hash(exe)==PIN
        contents={'check.exe':dict(bytes=exe.stat().st_size,sha256=PIN)}
        if sys.argv[1]!='1':
            from build_ce_recovery_reader import PIN as TREE_PIN
            from stage_gd13my_media import host_files
            meta=json.loads((WORK.parent/'Reports/renew-27-media-index.json').read_text(encoding='utf-8-sig'))['independent_recovery']
            pins=Path(meta['manifest']).read_bytes()
            assert sha256(pins).hexdigest()==TREE_PIN
            expected=json.loads(pins)['files']
            files=host_files(Path(meta['tree']))
            assert files.keys()==expected.keys() and len(files)==57
            for k,source in files.items():
                dest=tree/'USB'/source.relative_to(meta['tree'])
                if create:
                    dest.parent.mkdir(exist_ok=True,parents=True)
                    copyfile(source,dest)
                assert file_hash(dest)==expected[k]['sha256']
                if not positive and k=='model.bin':
                    b=dest.read_bytes()
                    assert len(b)==59
                    dest.write_bytes(b[:-1]+bytes([b[-1]^1]))
                contents['usb/'+k]=dict(bytes=dest.stat().st_size,sha256=file_hash(dest))
            assert (contents['usb/model.bin']['sha256']==expected['model.bin']['sha256'])==positive
        if create:
            manifest.write_text(json.dumps(dict(files=contents)))
    media=BUILD/'accel-recovery-trial/restored/merged.img'
    carrier=BUILD/'oem-full-execution/stock-usb.img'
    bench.ROM_PATH=BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'
    assert file_hash(bench.ROM_PATH)==ROM_SHA256
    assert file_hash(CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    import os
    os.environ['GD13MY_CLOCK_DLL']=str(CLOCK)
    cmd=['--media',media,'--stock-launcher','--calibrate','--micom-stock-dir',OEM/'GD13MY',
         '--usb-disk',carrier,'--staged-usb',bundle,'--staged-usb-32k',
         '--boot-clock-mhz','32','--ui-control',folder/'panel.txt',
         '--frame',folder/'oem.png','--seconds','1800']
    pin=file_hash(manifest)
    if positive:
        assert pin=='8dac8a6f0370472da2f7566ae53b444f026e7f3379c4c1c8f743671225759a70'
    if not positive and sys.argv[1]!='1':
        assert pin=='464f8dd7b1e19c9a50db98142b66486dd1efe4b91162153740bffbb5ac088a46'
    else:
        assert json.loads(manifest.read_bytes())['files']==contents
    if int(sys.argv[1]) in (4,5,8) or int(sys.argv[1])>=13:
        # Only the pinned fixtures with one executable at the root.
        inputs=[(3515346,25,467),(3714215,93,317),(4085081,190,348),
                (4331443,410,71),(4378152,18,12),(4441773,35,34),
                (4628205,110,71),(4681223,18,12),(4737327,35,34),
                (5050061,18,12),(5100259,35,34)]
        replay=folder/'actions.json'
        actions=[dict(ticks=t,command=['tap',str(x),str(y)]) for t,x,y in inputs]
        if positive:
            actions=actions[:9]  # Wait for the actual inventory terminal UART message.
        else:
            actions.append(dict(ticks=5462672,command=['stop']))
        replay.write_text(json.dumps(dict(ui_commands=actions)))
        i=cmd.index('--ui-control')
        cmd[i:i+2]=['--ui-replay',replay]
    from contextlib import nullcontext
    bare=WORK/'oasis29/bare29.img'
    if int(sys.argv[1])>=5:
        from oasis26_oem import MEDIA
        if int(sys.argv[1])!=7:
            media=MEDIA
        cmd[1]=media
        cmd+=['--disk',bare,'--empty-app-diagnostic']
    if positive:
        cmd[cmd.index('--seconds')+1]='14400'
    if positive or int(sys.argv[1]) in (8,9):
        cmd+=['--volatile-partition','2']
    if int(sys.argv[1])==10:
        observe_rejection(folder)
    with read_share(media),bind(bundle,pin) as check, (read_share(bare) if int(sys.argv[1])>=5 else nullcontext()):
        if positive:
            assert json.loads(manifest.read_bytes())['files']==contents
        if int(sys.argv[1])<5 or int(sys.argv[1])==7:
            assert file_hash(media)==DISK
        sys.argv[1:]=list(map(str,cmd))
        check()
        result=bench.main()
        check()
        return result


if __name__=='__main__':
    raise SystemExit(run())
