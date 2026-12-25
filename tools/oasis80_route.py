"""Offline route preference and last-publisher regression, not a live AA session."""
from pathlib import Path
import sys
from oasis77_media import Route77, home, phone, verify


def check(folder):
    root = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
    verify(folder, (root/'oasis78/idle.png', root/'oasis80/bt.png'))


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Route77
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=22)
    check(home.lab.WORK/'astra62'/tag)
