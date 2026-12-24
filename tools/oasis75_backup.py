"""Isolated .061 USB settings exercise on a disposable FAT volume."""
import sys
from pathlib import Path

import oasis47_phone as phone
import oasis54_home as home
from oasis65_replay import observed, schedule


class Backup75(observed(home.Home, False, 'chime66')):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        plan = schedule(False, 'idle65')
        # OEM menu, shortcut change, export, same backup, changed backup.
        self.plan = plan[:11] + [
            (23502815,'tap 630 179'), (23956627,'tap 495 107'),
            (24336246,'tap 630 244'), (24864252,'tap 685 107'),
            (25310363,'tap 630 179'), (25872003,'tap 630 244'),
            (26591244,'tap 640 433'), (27055096,'tap 640 433'),
            (27563672,'tap 495 107'), (28134125,'tap 708 32'),
            (28752665,'tap 720 436'), (30677376,'end')]


def verify(folder):
    from PIL import Image
    reference = (Path(__file__).resolve().parents[1] /
                 'docs/research/gd13my-hardware-acceleration/oasis75')

    def rgb(path):
        with Image.open(path) as image:
            if image.size != (800, 480):
                raise ValueError('unexpected LCD size')
            return image.convert('RGB').tobytes()

    for step, state in ((10,'restored'), (12,'saved'), (13,'same'), (17,'conflict'),
                        (19,'review'), (21,'restored')):
        if rgb(folder/f'before{step}.png') != rgb(reference/f'{state}.png'):
            raise ValueError(f'LCD mismatch at {step}: {state}')
    if rgb(folder/'before15.png') == rgb(folder/'before21.png'):
        raise ValueError('no shortcut change before restore')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError('fresh offline tag required')
    tag = sys.argv[1]
    home.Home = Backup75
    sys.argv[1:] = ['--preview66', tag]
    phone.main(audio50='claim56', offline55=tag, map65=13)
    verify(home.lab.WORK/'astra62'/tag)
