"""Personal emulator fixture only. Pin private source locally and never package it."""
from hashlib import sha256
from pathlib import Path
import shutil
import sys
from pyfatfs.PyFatFS import PyFatFS
from ce9_stage_probe import inventory
from build_ff10 import OUT,WORK

SOURCES = WORK/'rc5'
USB = {'planar':'14f768a93cc15c43ca918bd58c9d3042a64903703d9a665cb275062ee5892e5e',
       'mic':'ba7e4a808d34c5b0ad86e1b8d77b3855f22dfdba8a79ae2ac60579fcae53406b',
       'packed':'16e02085fd6bc57eb4c2a665ad6328ede1a360e4fa2341b12bdf34791905ba5a'}
PINS = {
    'phone.img':'b3bc43c7ad8b43e0905d9385baa7f10a614cb8026712f1a429310b44238089da',
    'rc-phone-port1.ps1':'cf183681c2158656d62876953a9cba93c62cf551348e2ce0658019c22bcab471',
    'rc-settings.py':'e1b5d7ef55f2c0255655ba6363d50561219f17d39876ba8897be13392904b9bd',
    'i30nav.dll':'aacc4f128408713ef0d91a2388bb0a92a53ed8074bbebb3a0e083fe094ef62ac',
    'i30ddraw.dll':'321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513',
    'i30sf9.dll':'7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0',
}


def pinned(path):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==PINS[path.name],path
    return data


def generate(mode):
    if not __debug__ or mode not in USB:
        raise ValueError('Choose planar, mic or packed with assertions enabled')
    folder=OUT/mode
    assert folder.resolve(strict=True)==folder
    source=SOURCES/'phone.img'
    dest=folder/'phone.img'
    assert not dest.exists() and shutil.disk_usage(OUT).free>9*1024**3
    PINS['i30usb.dll']=USB[mode]
    build=folder/'isolated-field-diagnostic-batch'
    patches=[(p.name,pinned(p)) for p in (
        build/'i30usb.dll',build/'i30nav.dll',Path('build/accel6-recheck/i30ddraw.dll'),
        WORK/'accel9-ce/probe3/i30sf9.dll')]
    launcher=pinned(SOURCES/'rc-phone-port1.ps1').decode('utf-8-sig')
    settings=pinned(SOURCES/'rc-settings.py').decode('utf-8-sig').replace('\r\n','\n')
    expected=inventory(source)
    assert len(expected)==127
    blob=pinned(source)
    with dest.open('xb') as f:
        f.write(blob)
    del blob
    with PyFatFS(str(dest),offset=1048576,preserve_case=True) as fs:
        for name,data in patches:
            path='/Application/NAVI/'+name
            expected[path.casefold()]=PINS[name]
            if fs.exists(path):
                fs.remove(path)
            fs.writebytes(path,data)
    assert len(expected)==128 and inventory(dest)==expected
    digest=sha256(dest.read_bytes()).hexdigest()

    assert launcher.count(SOURCES.as_posix()+'/')==4
    launcher=launcher.replace(SOURCES.as_posix()+'/',folder.as_posix()+'/')
    launcher=launcher.replace("$ErrorActionPreference='Stop'", """$ErrorActionPreference='Stop'
if ($Root -ne 'D:/GD13MY-Dev-Interim' -or $Version -ne '26' -or $UsbPort -ne '1-1' -or !$FieldDiagnostics -or
    $CloseViewer -or $OemInstalled -or $Baseline -or $RearResumeTest -or $ResumeVideoFocus) {
    throw 'Only the isolated phone fixture is allowed. Close any previous viewer normally first.'
}""")
    assert launcher.count('Only the isolated')==1
    launcher=launcher.replace('    Restore-TrialImage $app','    if (!(Test-Path -LiteralPath $app)) {throw "Missing fixture"}')
    settings=settings.replace("fs.writebytes('/i30-aa-accel.opt', b'S')","fs.writebytes('/i30-aa-accel.opt', b'D')")
    old="""if not fs.isfile('/i30-aa-usb-audio.opt'):
                fs.writebytes('/i30-aa-usb-audio.opt', b'')"""
    assert settings.count(old)==1 and settings.count("fs.writebytes('/i30-aa-accel.opt', b'D')")==1
    settings=settings.replace(old,"""if fs.isfile('/i30-aa-usb-audio.opt'):
                fs.remove('/i30-aa-usb-audio.opt')""")
    for name,text in (('phone.sha',digest),('rc-settings.py',settings),('launch.ps1',launcher)):
        with (folder/name).open('x',encoding='utf8',newline='\n') as f:
            f.write(text)
    print(mode,digest)


if __name__=='__main__':
    generate(*sys.argv[1:])
