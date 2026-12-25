"""Offline only. Time the stock .061 dispatcher on the same 27 candidate."""
from oasis79_media import PINS
from oasis81_av import Av81, SITES, launch

if __name__=='__main__':
    SITES[0x78d38]='c12200ebc7d800ea000053e3'
    PINS.update({
        0x534e0:'10402de90040a0e1020052e3',
        0x5350c:'20b800eb280094e50020a0e3',
        0x53510:'280094e50020a0e30010a0e3',
        0x5351c:'4a4dffeb303094e5081094e5',
        0x53520:'303094e5081094e52c0094e5',
        0x53538:'b09900eb4c309fe50fe0a0e1',
        0x5353c:'4c309fe50fe0a0e100f093e5',
        0x53544:'00f093e5ff1000e20400a0e1',
        0x53548:'ff1000e20400a0e10120a0e3',
        0x53554:'fcfeffeb0100a0e31080bde8',
    })
    if __import__('sys').argv[1].startswith('child'):
        # Bracket nested calls without changing the order of the stock messages.
        from check80_rear_owner import load
        b, image=load()
        for call in (0x26a70,0x26a90,0x26aa4,0x26abc,0x26ac8,0x26aec,0x26b00,
                     0x26b30,0x26b4c,0x26b6c,0x26b84,0x26b90,0x26ba4,0x26bd0,
                     0x26be0,0x26bf4,0x26c24,0x26c38,0x26c4c,0x26c64):
            for pc in (call,call+4):
                PINS[pc]=image[pc-b:pc-b+12].hex()
    launch(Av81,map65=27)
