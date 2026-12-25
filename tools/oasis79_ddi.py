"""Match key79a CPU samples to .061 DDI blocks. No mode changes or execution."""
from pathlib import Path
from oasis_dmb24 import Arm, DDI, checked


def identify(path, samples):
    d = Arm(checked(path, DDI), 0x1000)
    # Unicorn may report block entry instead of the actual store PC.
    d.check(0xcd60, 'ldr r3, [r2, #0x40]; orr r3, r3, r5; str r3, [r2, #0x40]')
    d.check(0x9290, 'bl #0x9fcc')
    d.check(0x9fd8, 'vdup.16 q4, r2')
    d.check(0xa004, 'vstmia r0!, {d8, d9, d10, d11, d12, d13, d14, d15}')
    d.check(0x96c0, 'mov r2, r8; mov r0, r5; str lr, [sp]; str r7, [sp, #4]; bl #0xa0e8')
    d.check(0xa0ec, 'mov r4, r0; mov r5, r1; mov r6, r2; mov r7, r3')
    d.check(0xa138, 'bl #0x9ef0')
    d.check(0xa168, 'vldmia r6!, {d8, d9, d10, d11, d12, d13, d14, d15}; '
                    'vstmia r4!, {d8, d9, d10, d11, d12, d13, d14, d15}; '
                    'subs r2, r2, #1; bne #0xa168')
    d.check(0xa1dc, 'add r6, r6, r7; subs sb, sb, #1; add r4, r4, r5; bne #0xa130')
    for label, pc, lr in [('zero',0xa004,0x9294),('key',0xa168,0xa13c)]:
        rows = samples[label]
        if [r['row'] for r in rows]!=[4,92,240,409]:
            raise ValueError('wrong sample rows')
        for r in rows:
            if (int(r['pc'],16)!=0xc08e0000+pc or int(r['lr'],16)!=0xc08e0000+lr
                    or r['pa']!=0x80cf0000+pc or r['size']!=8
                    or r['key']!=(label=='key') or r['zero']!=(label=='zero')):
                raise ValueError('unexpected DDI writer')
    return 'DDI fill block a004, copy block a168 (store a16c), display control block cd54 (store cd68)'


if __name__=='__main__':
    import json
    import sys
    print(identify(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes())))
