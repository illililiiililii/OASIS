"""Independently review both adverse rollback attempts. No media writes."""
from oasis27_cycle import (RUN, MANIFEST, RETURN, verify_stage, verify,
                           check, analyze, file_hash, STOCK)
from oasis27_full import inspect
from oasis27_windows import examine, mmap, apply
from av11_cold import reference
import json

PINS=[
    ('side27-install-prepared','a7c46168962a97b697801dbf75ef9782acd3b070b8083d8366dc770e6b1b487d'),
    ('side27-install-applied','0a1b764ac9f883033de3e9e86168f012e6580d8efb673d0c424b7f8e573cbabf'),
    ('side27-rejected-cold','f7c8220303d3c616fe3ca2655d245b4b2fde42d93238ad8c257f6c66c440a9fb')]
CASES=[
    ('side27-rejected-return','f802c1485d350cee5ab7ba0b9705b2f3609ee76c934300399f11dd305b96fba0',
     '7f3eaf0884400ca8aa2c7cde45bec115a82907e4ed11cfbda90766739972628e'),
    ('side27-after-fault-return','2fe30e6e69db141e27ae53fc11f5298210d507ce9a38846ecff32b0fa16d781d',
     'd54175068f19fe05a423b50f9a62c8264a0b7b7e4d03e2475dbcf2b2fc657df4')]


def review(index):
    name,pin,cold=CASES[index]
    root=RUN/name
    end=RUN/(name+'-cold')
    seeds=[(RUN/k/'writes.bin',v) for k,v in PINS[:2+index]]
    report=json.loads((root/'report.json').read_bytes())
    boot=json.loads((end/'report.json').read_bytes())
    assert report['requested_stage_passed'] and report['requested_stage']=='applied'
    assert {'manifest_crc_parent','app_header_md5_ok'}<=report['native_installer'].keys()
    assert not {'app_force_format_call','app_normal_format_enabled','app_format_helper'} & report['native_installer'].keys()
    assert boot['usb_storage'] is None and boot['stock_menu']['menu_event']
    assert boot['timer']['block_clock']=='native'
    reference('rollback',end/'oem.png')
    assert boot['internal_partitions'][0]['overlay_sectors']==0
    assert verify(root/'oem.allocation.jsonl',RETURN/'archive')['members']==117
    trace=analyze(root,seeds)
    assert trace['journal']==pin
    with STOCK.open('rb') as f,mmap.mmap(f.fileno(),524288*512,access=mmap.ACCESS_COPY,
                                         offset=2048*512) as data:
        for path,h in seeds:
            assert file_hash(path)==h
            apply(data,path)
        timeline=examine(data,root,set(),initial='equal_broken')
    assert timeline['boundaries']==trace['commands']
    installed=seeds+[(root/'writes.bin',pin)]
    for chain in (installed, installed+[(end/'writes.bin',cold)]):
        try:
            check(chain,True)
        except ValueError as exc:
            if str(exc)!='DiskA reserved FAT entries 000334d4 0fffffff':
                raise
            restored=dict(storage_pass=False,reason=str(exc))
        else:
            raise AssertionError('Known damaged volume passed')
    return dict(case=name,trace=trace,ownership=timeline,restored=restored,
                boot_journal=cold,stop=boot['stop'],menu=boot['stock_menu'],
                screen=file_hash(end/'oem.png'),usb=None,independent=False,
                deletion_warnings=(root/'oem.serial.log').read_bytes().count(b'DeleteFile: FAIL'))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Require assertions')
    inspect()
    MANIFEST[RETURN]='259a8756808bdcad34f30a10a5de4fbead9d421d267381a0360be2c8ef543f2e'
    verify_stage(RETURN)
    print(json.dumps([review(i) for i in range(2)],indent=2))
