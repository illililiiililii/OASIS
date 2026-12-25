"""Offline COW .061. Configure the OEM slot by touch, no USB export in this profile."""
from hashlib import sha256
from PIL import Image
import sys
from oasis77_media import Route77, home, phone

# menu80a: the flyout has a live map and clock outside the menu.
EMPTY = '0604eeefb4926078e8aefb1f72de106b8e88548953dbed7ffb7c7fd351bfc617'
DISABLED = 'ae44bc1cbb1022c9c22f09737bf711a9c420e44e4abb74b5ca6c01438d8881ff'
CHOSEN = 'ff149a56beb28cc0ec30d8787d2a509632c09bcb28ea41d624978de936a03d34'
STEPS = (
    ('5ebd153109426d4d6131276e3132d4f2222f185085c66e804cf74d24584aeae4','tap 40 379'),
    ('e0c16a541ff3f4bce9590bb4683a789529653666500e93c38ce7bfdf36ab273b','tap 39 378'),
    ('abb26a16355b4dcbbcc64952a70928c6705b3b192ce4c542f9e3af4e7d1edc73','tap 143 123'),
)


class Menu(Route77):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.plan = [(20020896, 'tap 778 461'), (21020896, 'tap 53 32'), (24700000, 'end')]
        from unicorn import UC_HOOK_CODE
        from oasis79_key import pa
        def called(c, pc, size, sig):
            where = pa(c, pc)
            if where and self.contains_ram(where, 12) and bytes(c.mem_read(where, 12)).hex()==sig:
                print('stock80', self.clock_ticks(), self.slot80, hex(pc), flush=True)
        for pc, sig in ((0x101718,'f04f2de91cd04de20140a0e1'),(0x101f4c,'0a0053e36000001a08449fe5'),
                        (0x2f410,'f0402de9000052e30070a0e1'),(0x10271c,'3c869fe54c180be50540a0e1')):
            self.cpu.hook_add(UC_HOOK_CODE,called,sig,begin=pc,end=pc)
        self.slot80 = 0
        self.last80 = 0

    def save(self, name):
        super().save(name)
        folder = self.output.parent
        if (name != 'lcd' or not self.sequence65 or self.slot80 >= 7 or
                (folder/'input').exists() or self.clock_ticks() < self.last80 + 16384):
            return
        n = self.slot80
        path = folder/'lcd.png'
        if not path.exists():
            return
        with Image.open(path) as pic:
            img = pic.convert('RGB')
        if img.size != (800,480):
            raise ValueError('unexpected LCD dimensions')
        digest = sha256(img.tobytes()).hexdigest()
        menu = img.crop((6,110,328,307))
        if not n:
            if sha256(menu.tobytes()).hexdigest() != EMPTY:
                return
            op = 'tap 86 145'
        elif n <= 3:
            pin, op = STEPS[n-1]
            if digest != pin:
                return
        elif n == 4:
            # Only save the exact stock guidance choice from our first session.
            if digest != CHOSEN:
                return
            op = 'tap 708 435'
        elif n == 5:
            if self.clock_ticks() < self.last80 + 720896:
                return
            op = 'tap 53 32'
        else:
            if sha256(menu.tobytes()).hexdigest() != DISABLED:
                return
            op = 'tap 86 145'
        (folder/f'step{n}.png').write_bytes(path.read_bytes())
        self.last80 = self.clock_ticks()
        self.slot80 += 1
        self.plan = [(self.last80, op), (self.last80+3000000, 'end')]
        if n == 6:
            self.plan = [(self.last80, op), (self.last80+560000, 'tap 53 32'),
                         (self.last80+940000, 'end')]


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isascii() or not sys.argv[1].isalnum():
        raise ValueError('fresh tag required')
    tag = sys.argv[1]
    home.Home = Menu
    sys.argv[1:] = ['--menu80', tag]
    phone.main(audio50='claim56', offline55=tag, map65=22)
    folder = home.lab.WORK/'astra62'/tag
    for index, pin in ((2,EMPTY),(8,DISABLED)):
        with Image.open(folder/f'before{index:02d}.png') as pic:
            if sha256(pic.convert('RGB').crop((6,110,328,307)).tobytes()).hexdigest() != pin:
                raise ValueError('stock slot changed before touch')
