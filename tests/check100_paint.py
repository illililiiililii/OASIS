"""Reproduce the bad PC55 caption reference independently of a new boot."""
from hashlib import sha256
import json
from PIL import Image,ImageChops
from check100_return import DOC, ROOT, TAG, full_pane, BUTTON


def check():
    if not __debug__:
        raise ValueError('require checked archive')
    folder=ROOT/(TAG+'2')
    old=DOC.parent/'oasis89/quick89-home.png'
    assert sha256(old.read_bytes()).hexdigest()=='db6e41354f3a583e87654244d2144865babe68fff9ab68e2d75c90b4ff824690'
    with (Image.open(old) as prior, Image.open(DOC/'route99-home.png') as partial,
          Image.open(folder/'first-home100.png') as first, Image.open(folder/'lcd.png') as last):
        ref=prior.convert('RGB')
        end=last.convert('RGB')
        assert sha256(end.tobytes()).hexdigest()=='8c8d8a3686819595594f721e4eb53a254a07dc52de1c2597086b63aa7670d9a7'
        assert first.crop(BUTTON)==end.crop(BUTTON)==ref.crop(BUTTON)
        assert not full_pane(first,ref) and not full_pane(partial,ref) and full_pane(end,ref)
        pane=(400,60,800,480)
        assert ref.crop(pane)==end.crop(pane)
        delta=ImageChops.difference(end,partial.convert('RGB'))
        card=(424,96,776,352)
        d=delta.crop(card)
        assert d.getbbox()==(41,162,320,169) and sum(any(p) for p in d.get_flattened_data())==544
        assert not (folder/'nav-home.png').exists()
        return dict(physical=False,aa_launched=False,passed=False,
                    difference_in_card=544,caption_rows=[258,265],pane_pixels=400*420,
                    pane_sha256=sha256(end.crop(pane).tobytes()).hexdigest())


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
