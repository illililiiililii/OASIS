"""Exercise an actual parked CE session against the existing local synthetic peer."""
import sys
from hashlib import sha256

from check89_guest import main
from check89_navikey import PARK,RESUME,screen,v,NAVIGATION_MENU_PACKET,map_match
from check89_renderer import Touch46,home_target
from check92_status import REFERENCE,BACK,LAST

# Match the intact control labels from the independent no-phone boot.
# Service, decoder, device status, free memory and the launch check remain live.
LABELS={
    'connection':'6d81cc45d748205c3a942aa5f3871aec89c207f3dfaea35e12a27b15bedc61d0',
    'info':'73858090ebc604979f2d51fe52f91c490373e40dcfa68f87c412b9716c4be4f4',
    'status':'ddc0a642f4516ddee4bf27c9af61f09fb77d9afafa6484e48f658c506e4776e1',
}
VISIT=(('menu',(400,135)),('setting',(673,103)),('other',(69,437)),('other4',(602,247)),
       ('start',LAST),('connection',LAST),('info',LAST),('status',BACK),('info',BACK),
       ('connection',BACK),('start',BACK),('other4',(716,438)),('return',None))


def pin(pic,box):
    return sha256(pic.crop(box).tobytes()).hexdigest()


class Parked(Touch46):
    steps=VISIT
    def matches_panel(self,pic,tag):
        if tag in LABELS:
            return pin(pic,(0,0,525,480))==LABELS[tag]
        return pin(pic,(0,80,800,480))==REFERENCE[tag]

    def ready_button(self,pic,now):
        if pin(pic,(420,374,536,456))!='9e929ab8dcc9246cde4abcaff0c0b01df5fbe7f292c31e2f0221d671e4667563':
            return False
        self.phase='settings'
        self.visit=0
        self.step_tick=now
        self.stable=None
        self.report_key('menu-contact')
        self.tap(473,410)
        return False

    def inspect_projection(self):
        super().inspect_projection()
        if self.phase!='settings' or self.closing.is_set():
            return
        now=self.clock_ticks()
        p=self.phone_port
        u=self.uart.output
        assert u.count(PARK)==1 and not u.count(RESUME) and p.focus==2
        assert p.tls is self.owner89 and p.acks==p.sent==30 and not p.in_flight
        tag,target=self.steps[self.visit]
        if now-self.step_tick>18*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='unconfirmed-'+tag
            self.report_key('incomplete-'+tag)
            self.closing.set()
            return
        pic=screen(self.last_frame)
        if pic is None or self.held_contact is not None:
            self.stable=None
            return
        if tag=='return':
            ok=home_target(pic,self.home) or map_match(pic,self.full)
        elif tag=='start':
            ok=pin(pic,(0,404,800,480))=='792b4f3b824ebe5695d915dc8fb2b0e4825de2a98a64b9ebf163fbd1867d6199'
        else:
            ok=self.matches_panel(pic,tag)
        if not ok:
            self.stable=None
            return
        if self.stable is None:
            self.stable=now
        if (now-self.stable)*1000<(1500 if tag=='status' else 550)*v.GUEST_TICKS_PER_SECOND:
            return
        self.report_key('visit%d-%s'%(self.visit,tag))
        self.visit+=1
        self.stable=None
        self.step_tick=now
        if target is not None:
            self.tap(*target)
            return
        self.phase='return'
        if home_target(pic,self.home):
            self.tap(664,30)
        else:
            self.submit_input(NAVIGATION_MENU_PACKET,now)

    def route_end(self):
        result=super().route_end()
        result['status_visits']=getattr(self,'visit',0)
        result['returned'] &= result['status_visits']==len(self.steps)
        return result


if __name__=='__main__':
    number,=sys.argv[1:]
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('new numbered isolated CE session required')
    main('mtls89renderStatus93'+number,'retire','stages',guest=Parked,home=True,renderer=52)
