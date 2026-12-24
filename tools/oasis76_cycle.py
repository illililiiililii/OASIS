"""Bounded offline CE soak. Exercise file reload, validation, view teardown and cancellation."""
import sys
from hashlib import sha256
from oasis76_restore import Review76, home, phone

CYCLES = 10
LOOP = ('tap 685 107', 'tap 630 244', 'tap 640 433', 'tap 708 32',
        'tap 708 32', 'tap 124 107')


class Cycle(Review76):
    all_values = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        start = self.plan[35][0]  # first fully restored Start tab
        self.plan = self.plan[:35] + [(start+400000*i,op)
            for i,op in enumerate(LOOP*CYCLES + ('tap 708 32','tap 720 436','end'))]

    def issue65(self):
        super().issue65()
        if self.sequence65 >= 36:
            ram = home.v.sample_free_pages(self).get('guest_available_bytes')
            print('cycle76',self.sequence65,self.clock_ticks(),ram,flush=True)


def verify(folder):
    from PIL import Image
    def digest(i):
        with Image.open(folder/f'before{i:02}.png') as im:
            return sha256(im.convert('RGB').tobytes()).digest()
    # Every visit must show the same controls. Check the loaded settings
    # against the prior restore, not just a potentially inert repeated page.
    expected = [digest(i) for i in (36,37,29,33,29,37)]
    if len(set(expected))!=4:
        raise ValueError('missing state')
    for i in range(36,37+len(LOOP)*CYCLES):
        if digest(i)!=expected[(i-36)%len(LOOP)]:
            raise ValueError(f'LCD changed at {i}')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise ValueError('fresh offline tag required')
    tag = sys.argv[1]
    home.Home = Cycle
    sys.argv[1:] = ['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=14)
    verify(home.lab.WORK/'astra62'/tag)
