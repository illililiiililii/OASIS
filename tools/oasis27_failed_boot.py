"""Cold observe the rejected OEM state in a new no-USB volatile instance only."""
import json
from shutil import disk_usage
import sys
import subprocess
from oasis27_cut import setup
from oasis27_full import inspect
from oasis26_oem import OPS, RUN, MEDIA, STOCK, NAV, WORK, OEM, file_hash, DISK_START_LBA


def run():
    setup()
    failure=inspect()
    assert failure['refusal'] and failure['errors112']==16
    assert disk_usage(WORK).free>10*1024**3
    dest=RUN/'side27-rejected-cold'
    dest.mkdir()
    seeds=[(RUN/'side27-install-prepared/writes.bin','a7c46168962a97b697801dbf75ef9782acd3b070b8083d8366dc770e6b1b487d'),
           (RUN/'side27-install-applied/writes.bin',failure['trace']['journal'])]
    command=[sys.executable,OPS,'--media',MEDIA,'--stock-launcher','--calibrate',
             '--micom-stock-dir',OEM/'GD13MY','--volatile-writes','--disk',STOCK,
             '--frame',dest/'oem.png','--trace-ucomh','--without-usb',
             '--software-gl-app',NAV,'--boot-clock-mhz',4.5,
             '--seconds',1200,'--ram-journal',dest/'writes.bin']
    for path,pin in seeds:
        assert file_hash(path)==pin
        command+=['--update-journal',path]
    with (dest/'report.json').open('xb') as out,(dest/'stderr.log').open('xb') as err:
        subprocess.run(list(map(str,command)),stdout=out,stderr=err,check=True)
    report=json.loads((dest/'report.json').read_bytes())
    assert report['usb_storage'] is None and report['write_scope']=='volatile'
    for path,pin in seeds:
        assert file_hash(path)==pin
    for low,high in report['overlay_lba_ranges']:
        for start,count in ((4098,16),(0x81002,16),(0xcd002,64)):
            assert high<DISK_START_LBA+start or low>=DISK_START_LBA+start+count
    print(json.dumps(dict(stop=report['stop'],menu=report['stock_menu'],
                          lcd=file_hash(dest/'oem.png'),journal=file_hash(dest/'writes.bin'),
                          source=failure['trace']['journal'],installation_approved=False),indent=2))


if __name__=='__main__':
    run()
