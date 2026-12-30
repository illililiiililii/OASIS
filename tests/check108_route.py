"""Manual NAVI and BT / USB guidance in one private closed CE session."""
import sys
from unittest.mock import patch
from check100_trace import CompleteHome,renderer,main,ROOT
from check104_external import v,marker,TAG,Guidance,Traced
from check89_navikey import NAVIGATION_MENU_PACKET
from check108_profile import EXPECTED,TARGET
from hashlib import sha256


class ParkPeer(Guidance):
    lost=None

    def handle(self,m):
        if (m.channel,m.code)==(0,19) and self.mode=='done':
            assert self.lost is None and self.acks==30 and self.pcm_stopped
            assert m.payload==bytes([8,3,16,1]),m.payload.hex()
            self.lost=self.clock()
            return Traced.handle(self,m)
        super().handle(m)

    def evidence(self):
        return dict(super().evidence(),park_full_loss=self.lost)


class Route108(CompleteHome):
    def inspect_projection(self):
        # The existing USB comparison separately requires all 66 AAC units.
        # External music forbids the USB media service and any media unit.
        if self.phase!='projected':
            return super().inspect_projection()
        v.WindowedRun.publish_frame(self)
        p=self.phone_port
        if (p.acks==30 and p.pcm_stopped and p.guide_acks==12 and p.focus==1
                and marker(self.last_frame,29*11)['ok']):
            assert not p.in_flight and p.sent==30 and not p.sent_au
            assert p.mode=='done' and 4 not in p.advertised_channels
            self.report_key('before')
            self.phase='park'
            self.submit_input(NAVIGATION_MENU_PACKET,self.clock_ticks())

    def route_end(self):
        proof=super().route_end()
        proof['map_witness']=self.uart.output.count(b'O108 ')
        return proof


def verify_route(data):
    peer=data['external']
    assert peer['mode']=='done' and data['tls'] and data['lcd'] and not data['endpoint']['pending']
    assert [d[:2] for d in peer['decisions']]==[['startup',6],['request',1],['rejoin',6]]
    assert len(peer['prompt'])==data['guide']==12
    assert peer['prompt'][0][1]<peer['prompt'][-1][1] and peer['decisions'][-1][3]<30
    assert peer['park_full_loss']>=peer['decisions'][-1][2]
    assert not data['asc'] and not data['audio_sent'] and 4 not in data['advertised']
    assert data['frames']==data['video']==len(data['ack'])==42 and data['ack'][30]['keyframe']
    assert len(data['surfaces'])==42 and all(s['ok'] for s in data['surfaces'])
    n=data['navi']
    assert n['phase']=='end' and n['same_session'] and n['manual_key'] and n['map_witness']==1
    assert n['status_visits']==len(Route108.steps)-1 and not n['map_button_returned']
    assert list(n['counts'])==[2,2,1,1,3,[0]*8,[1,2,1]]
    assert [tuple(p) for p in n['notices']]==[('map_return93',True),('map_return93',False)]
    assert data['exit_seen'] and data['goodbye'] and data['stop']=='guest_stopped'


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/(TAG+'Route'+n)).exists():
        raise ValueError('use a fresh numbered PC run')
    assert sha256(TARGET.read_bytes()).hexdigest()==EXPECTED['paired']
    with patch.dict(renderer.PROFILES,{58:(TARGET,EXPECTED['paired'],8)}):
        main(TAG+'Route'+n,'retire','stages',guest=Route108,home=True,renderer=58)


if __name__=='__main__':
    # Use the imported class identity checked by the shared launcher.
    from check108_route import run as launch
    n,=sys.argv[1:]
    launch(n)
