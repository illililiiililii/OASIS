"""Enhanced settings on a fresh COW, including a full map and touch-only AA return."""
import sys
from hashlib import sha256
from PIL import Image

from check100_trace import CompleteHome,ROOT,main,renderer
from check93_status_session import Parked,pin,home_target,map_match,BACK,LAST
from check96_route_session import Route

TAGS={64:'mtls89renderFooter174x',60:'mtls89renderControls111x',62:'mtls89renderControls112x',63:'mtls89renderControls113x'}
SOURCE=ROOT/'mtls89renderExternal104Route2'


class Controls(CompleteHome):
    steps=Route.steps[:4]+(
        ('startup',(720,242)),('changed',(720,242)),('restored',(300,105)),
        ('sound',(503,106)),('shortcuts',(692,100)),('backup',(132,104)),
        ('startup',LAST),('connection',(620,240)),('media',(717,432)),
        ('media',(645,369)),('startup',(660,371)),('pending',LAST),
        ('connection',(620,240)),('media',(643,371)),('pending',(660,371)),
        ('startup',BACK),('other4',(716,438)),('full-map',(142,34)),('home-return',None))

    def route_begin(self):
        super().route_begin()
        with Image.open(SOURCE/'nav-visit4-start.png') as view:
            assert sha256(b'P6\n800 480\n255\n'+view.tobytes()).hexdigest()==(
                'fe569d6cf17932dd58e4fae62b3bc2b1fc3517d1433cfb137786a06f56a0a59a')
            self.left111=pin(view,(0,80,525,480))

    def matches_panel(self,pic,tag):
        if tag in ('startup','changed','restored','pending'):
            return pin(pic,(0,80,525,480))==self.left111
        if tag in ('sound','shortcuts','backup'):
            # First observation of the new tab. Check individual controls offline.
            i=('sound','shortcuts','backup').index(tag)+1
            stripe=pic.crop((86+i*190,132,144+i*190,135))
            return all(r>115 and g>190 and b>230 for r,g,b in stripe.getdata())
        if tag=='full-map':return map_match(pic,self.full)
        if tag=='home-return':return home_target(pic,self.home)
        return super().matches_panel(pic,tag)

    def inspect_projection(self):
        # No Manual fallback. A missing Home button must fail the visit.
        Parked.inspect_projection(self)

    def route_end(self):
        return Parked.route_end(self)


def run(n,profile=60):
    tag=TAGS[profile]+n
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh numbered COW required')
    target,pin,_=renderer.PROFILES[profile]
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=profile)


if __name__=='__main__':
    from check111_controls import run as launch
    profile=63 if sys.argv[1:2]==['fresh'] else 62 if sys.argv[1:2]==['retire'] else 60
    n,=sys.argv[2:] if profile!=60 else sys.argv[1:]
    launch(n,profile)
