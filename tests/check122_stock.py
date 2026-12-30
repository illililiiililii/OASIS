"""Verify the pinned .061 LibRadio preset request, receive and slot selection paths."""
from hashlib import sha256
import json
from check96_vehicle import INDEX,pefile,capstone
from oasis53_arm import stock


def check():
    if not __debug__:raise ValueError('require checks')
    d=stock()['LibRadio.dll']
    m=json.loads((INDEX/'symbols.json').read_bytes())['modules']['DiskA/Application/Av/LibRadio.dll']
    assert d[:2]==b'MZ' and sha256(d).hexdigest()==m['sha256']=='24dbe4911ff2db795904a74801861d4cb7a7b520355b6e362adfc04b336c75e1'
    exports={name:pc for pc,name in m['exports'].values()}
    assert exports['lRadioRequestBasicStatus']==0x1068 and exports['lRadioRequestPresetStatus']==0x1078
    assert exports['lRadioPresetRead']==0x1230
    arm=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    with pefile.PE(data=d,fast_load=True) as pe:
        image=pe.get_memory_mapped_image()
    for pc,expected in {
        0x1070:'b #0x2294',0x22e4:'mov r1, #0x49',0x1080:'b #0x2304',0x2354:'mov r1, #0x4a',
        0x2e78:'mov r2, #1',0x2e7c:'mov r1, #0x2a',0x2e80:'strb r5, [sp]',
        0x3ee4:'cmp r3, #0x5a',0x3ee8:'beq #0x3f38',0x3f48:'b #0x3778',
        0x37e8:'mov r2, #6',0x3880:'ldrb r1, [fp, #7]',0x38d8:'add r3, r3, #0x300',
        0x38dc:'add r3, r3, #0x6b',0x3914:'cmp r0, #6',0x3930:'mov r8, #6',
        0x3938:'add r1, r7, #8',0x393c:'mov r2, #8',0x39bc:'ldrb r3, [r3, #0x38]',
        0x3a9c:'cmp r1, #6'}.items():
        op,=arm.disasm(image[pc:pc+4],pc)
        assert op.mnemonic+' '+op.op_str==expected,hex(pc)
    return dict(physical=False,stock_executed=False,sha256=m['sha256'],basic=0x49,
                presets=0x4a,selection=0x2a,receiver=0x5a,slots=6,labels=8)


if __name__=='__main__':print(json.dumps(check(),indent=2))
