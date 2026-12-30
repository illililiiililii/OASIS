"""Closed PC53 session. Original strict TLS, ACK, retirement and map return checks."""
import sys
from unittest.mock import patch

from check93_status_session import Parked,main,pin,VISIT,BACK,LAST
from check96_route_ui import PROFILE,renderer
from check93_manual import Manual

CARD=(PROFILE[0].with_name('card96-5.pc'),'4afeccc49eb0e8d7467cde7f183a459ae639511c5274ca4e3612b6a80df4e21f',8)


NEXT_TAG = 'mtls89renderNext99manual'
NEXT = (CARD[0].with_name('next96-2.pc'),
        'be849697f3728590dd38c1be8884362920302566f579f20fe9321cf00f2c80f9',8)


class Route(Parked):
    steps=VISIT[:5]+(('connection',(620,240)),('media',(655,436)),('media',(636,370)),
                     ('start',LAST),('connection',(620,240)),('media',BACK),
                     ('connection',BACK))+VISIT[-3:]

    def matches_panel(self,pic,tag):
        if tag=='connection':
            return pin(pic,(0,0,525,480))=='f4612c61c169a35aabf476dbd25fe07aec046d1935c36d5dceea776962bce023'
        if tag=='media':
            # Identify the menu only. Audit changing fields independently.
            return (pin(pic,(0,208,520,404))=='8118c671851edefd2e6d6355595aa3fec46ef15cd64267700a5d40ef893cfde7'
                    and pin(pic,(0,72,800,140))=='0bc182e3f6f73666459a7c858b69901b35e0736af9b563532bef0d03d807b649')
        return super().matches_panel(pic,tag)


class ManualRoute(Route,Manual):
    """Existing deliberate MICOM key after failed map, never an automatic rebind."""


if __name__=='__main__':
    card=sys.argv[1:2]==['card']
    manual=card or sys.argv[1:2]==['manual']
    number,=sys.argv[2:] if manual else sys.argv[1:]
    if not __debug__ or not number.isascii() or not number.isdecimal():
        raise ValueError('new numbered private CE session required')
    if card:
        with patch.dict(renderer.PROFILES,{54:CARD}):
            main('mtls89renderCard96manual'+number,'retire','stages',guest=ManualRoute,home=True,renderer=54)
        sys.exit(0)
    with patch.dict(renderer.PROFILES,{53:PROFILE}):
        tag='mtls89renderRoute96'+('manual' if manual else 'x')+number
        main(tag,'retire','stages',guest=ManualRoute if manual else Route,home=True,renderer=53)
