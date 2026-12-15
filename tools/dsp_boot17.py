"""OASIS guest-only observer. Fingerprint loaded stock DDR at each alive request."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys
import struct
import pefile

BASE=0x83c00000
SIZE=4<<20
BRIDGE=Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/dsp_bridge.dll')
DIGEST='389a141921b88a45b67699d47efe1cfc00e5098ef859db4a941459706fc0310a'

def segments():
    raw=BRIDGE.read_bytes()
    if sha256(raw).hexdigest()!='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae':
        raise ValueError('wrong bridge')
    with pefile.PE(data=raw) as pe:
        img=pe.get_memory_mapped_image()
        base=pe.OPTIONAL_HEADER.ImageBase
    return [(d-BASE,n,sha256(img[src-base:src-base+n]).digest())
            for d,n,src in struct.iter_unpack('<III',img[0x254410:0x254410+600])]

def classify(data,table):
    if len(data)!=SIZE or len(table)!=50:
        raise ValueError('incomplete capture')
    missing=[i for i,(pos,n,h) in enumerate(table) if sha256(data[pos:pos+n]).digest()!=h]
    # Only normalize the private host copy. No bytes written to the guest.
    masked=bytearray(data)
    masked[0x800:0x808]=bytes(8)
    return dict(different_segments=missing,whole_except_handshake=sha256(masked).hexdigest()==DIGEST)

def instrument(base):
    table=segments()
    class StockProbe(base):
        previous=None
        changes=0
        def poll_devices(self,cpu):
            if (self.clock_units>=self.next_poll_units and self.clock_ticks()<350*32768
                    and self.changes<32 and self.contains_ram(BASE,SIZE)):
                pair=struct.unpack('<II',cpu.mem_read(BASE+0x800,8))
                state=(pair[0]==0xabcd5678,pair[1]==0x5a5a7c7c)
                if state!=self.previous:
                    self.previous=state
                    row=dict(ticks=self.clock_ticks(),request=state[0],response=state[1])
                    if state[0]:
                        row.update(classify(cpu.mem_read(BASE,SIZE),table))
                    with Path(self.output).with_suffix('.dsp17.jsonl').open(
                            'x' if not self.changes else 'a',encoding='ascii') as fp:
                        print(json.dumps(row),file=fp)
                    self.changes+=1
            return super().poll_devices(cpu)
    return StockProbe

if __name__=='__main__':
    import view_gd13my as viewer
    viewer.WindowedRun=instrument(viewer.WindowedRun)
    sys.argv.pop(0)
    runpy.run_path(sys.argv[0],run_name='__main__')
