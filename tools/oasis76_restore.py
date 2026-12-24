"""Offline CE: change six or eight values after export, then restore them in one review."""
import sys

from oasis75_backup import Backup75, home, phone


class Review76(Backup75):
    all_values = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        steps = [(124,107), (630,244), (630,306), (630,370),
                 (305,107), (630,179), (630,306), (495,107), (630,244),
                 (685,107), (630,244), (630,244), (630,306), (630,370),
                 (640,433), (630,370), (630,370), (630,433), (630,433),
                 (495,107), (124,107), (685,107), (630,179), (708,32),
                 (720,436)]
        if self.all_values:
            steps.insert(23-12, (630,179))  # restore startup before other preferences
            steps.insert(18-12, (630,244))  # raise attenuation as well
            steps.insert(13-12, (630,179))  # change startup
        ops = [f'tap {x} {y}' for x,y in steps] + ['end']
        self.plan = self.plan[:11] + [
            (23502815 + i*500000, op) for i,op in enumerate(ops)]


def verify(folder, all_values=False):
    from PIL import Image, ImageChops
    from pathlib import Path
    reference = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis75'

    def image(path):
        with Image.open(path) as im:
            if im.size != (800,480):
                raise ValueError('wrong resolution')
            return im.convert('RGB')

    def lcd(step):
        return image(folder/f'before{step:02}.png')

    # Compare the LCD immediately around each tap. The extended run adds
    # startup, attenuation level and startup restore before the original actions.
    def shifted(i):
        return i + sum(i>=extra for extra in (13,18,23)) if all_values else i

    for a,b in ((10,32),(28,29),(30,31)):
        if ImageChops.difference(lcd(shifted(a)),lcd(shifted(b))).getbbox():
            raise ValueError(f'LCD mismatch {a}/{b}')
    if ImageChops.difference(lcd(13),lcd(shifted(33))).getbbox():
        raise ValueError('startup not restored')
    changes = [(shifted(i),low,high) for i,low,high in (
        (13,220,260),(14,284,324),(15,348,388),(17,156,260),(18,284,324),
        (20,220,260),(23,220,260),(24,284,324),(25,348,388),(27,348,388),(29,412,452))]
    if all_values:
        changes.extend(((13,156,196),(19,220,260),(25,156,196)))
    for i,low,high in changes:
        box = ImageChops.difference(lcd(i),lcd(i+1)).getbbox()
        if not box or box[0]<580 or box[2]>760 or box[1]<low or box[3]>high:
            raise ValueError(f'unexpected selection change {i}: {box}')
    for i,name in ((32,'restored'),(35,'same')):
        if ImageChops.difference(lcd(shifted(i)),image(reference/f'{name}.png')).getbbox():
            raise ValueError(f'unexpected final state {name}')


if __name__ == '__main__':
    if sys.argv[2:] == ['--all-values']:
        Review76.all_values = True
        sys.argv.pop()
    if not __debug__ or len(sys.argv) != 2:
        raise ValueError('fresh offline tag required')
    tag = sys.argv[1]
    home.Home = Review76
    sys.argv[1:] = ['--preview66', tag]
    phone.main(audio50='claim56', offline55=tag, map65=14)
    verify(home.lab.WORK/'astra62'/tag, Review76.all_values)
