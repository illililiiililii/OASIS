"""Drive the minimal menu with the real .061 dispatcher and a closed USB peer."""
from copy import copy
from hashlib import sha256
import json
from PIL import Image
from check89_factory import build, DOC, RECT
from check89_guest import Guest,main
from check89_live import mount,read_files
from check89_tail import entry


def prepare(image,parts,sectors,expected):
    doc=(DOC/'oasis89/factory89arm.json').read_bytes()
    evidence=json.loads(doc)
    assert len(evidence['checks'])==13 and evidence['rect']==list(RECT)
    base,swap=build()
    assert set(base)==set(swap) and len(swap)==4
    for source,stage in ((base,'before'),(swap,'after')):
        assert {k:[len(v),sha256(v).hexdigest()] for k,v in source.items()}==evidence[stage]
    assert all(expected[k]==sha256(v).digest() for k,v in base.items())
    with mount(image,parts,sectors,0,True) as fs:
        paths={p.casefold():p for p in fs.walk.files('/')}
        for name,value in swap.items():
            with fs.openbin(paths[name],'r+') as handle:
                assert handle.write(value)==len(value)
                if len(value)<len(base[name]):
                    assert (len(value)+511)//512==(len(base[name])+511)//512
                    handle.truncate(len(value))
    with mount(image,parts,sectors,0) as fs:
        delta={k:sha256(v).digest() for k,v in swap.items()}
        assert read_files(fs)==expected|delta
        assert all(bytes.fromhex(entry(fs,p)[0])==digest for p,digest in delta.items())
    return sha256(doc).hexdigest()


class Menu(Guest):
    native_menu_touch=(399,439)

    def publish_frame(self):
        if self.menu_touch_at is not None and not self.projection_tap_sent:
            # Shot creation precedes scanout. Use the OEM controls AND the live
            # normal-state launcher, with no guessed host-time grace period.
            ready=any(self.display.scanout_matches(800,480,s) for s in self.signatures)
            self.menu_touch_at=0 if ready else float('inf')
        super().publish_frame()

    def tap(self,x,y):
        if not self.projection_tap_sent and (x,y)==self.native_menu_touch:
            assert self.navigation_ready and self.menu_requested
            display=copy(self.display)
            display._last_scanout=display._snapshot_reader=display.uyvy_converter=None
            _,pic=display.capture_rgb(self.cpu.mem_read,self.contains_ram)
            assert len(pic)==1152015 and pic.startswith(b'P6\n800 480\n255\n')
            assert any(all(pic[15+i:18+i]==c for x0,y0,c in group for i in ((y0*800+x0)*3,))
                       for group in self.signatures)
            with (self.output.parent/'menu89.png').open('xb') as f:
                Image.frombytes('RGB',(800,480),pic[15:]).save(f,format='PNG')
            self.factory_tap=dict(pixel=sha256(pic).hexdigest(),xy=[x,y],tick=self.clock_ticks())
        super().tap(x,y)


if __name__=='__main__':
    import sys
    if len(sys.argv)!=2 or not sys.argv[1].startswith('mtls89factory'):raise ValueError('private tag only')
    from check89_guest import lab
    from gd13my_display import RGB565
    from patch_gd13my_settings import paint_menu_button,FONT,TITLE
    from av11_cold import reference
    art=paint_menu_button(0,TITLE,FONT)
    aa=tuple((295+x,413+y,RGB565[int.from_bytes(art[i:i+2],'little')])
             for x,y in ((29,26),(22,27),(100,11),(186,34),(150,46)) for i in ((52-y)*420+x*2,))
    Menu.signatures=tuple(reference('rollback',lab.WORK/'accel10'/part/'oem.png')+aa
                          for part in ('coldret','coldfour'))
    main(sys.argv[1],'wire',guest=Menu,art=prepare)
