"""PC63 external music + USB guidance. Demand real Home taps in the same CE session."""
from hashlib import sha256
import sys

from check111_controls import Controls,ROOT,renderer,main
from check108_route import Route108,TAG
from check89_navikey import PARK,RESUME,WHY

PREFIX=TAG+'RouteControls'


class External(Controls):
    def inspect_projection(self):
        if self.phase=='projected':
            return Route108.inspect_projection(self)
        return super().inspect_projection()

    def route_end(self):
        result=super().route_end()
        p=self.phone_port
        u=self.uart.output
        # The AAC-specific 'returned' check must stay false without service 4.
        assert not result['returned']
        result['external_touch']=(self.phase=='end' and result['same_session'] and
            result['status_visits']==len(self.steps) and p.focus_history==[1,2,1] and
            u.count(PARK)==u.count(RESUME)==1 and p.sent==p.acks==42 and
            not any(u.count(b'O62 '+x) for x in WHY) and p.guide_acks==12 and
            not p.sent_au and 4 not in p.advertised_channels and not p.in_flight)
        return result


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
    assert n['phase']=='end' and n['same_session'] and n['external_touch']
    assert n['status_visits']==len(Controls.steps)==23
    assert list(n['counts'])==[3,3,1,1,2,[0]*8,[1,2,1]]
    assert data['exit_seen'] and data['goodbye'] and data['stop']=='guest_stopped'


def run(n):
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/(PREFIX+n)).exists():
        raise ValueError('use a fresh numbered PC run')
    target,digest,_=renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest()==digest
    main(PREFIX+n,'retire','stages',guest=External,home=True,renderer=63)


if __name__=='__main__':
    from check114_external import run as launch
    n,=sys.argv[1:]
    launch(n)
