"""Read the baked-in number from the .061 simulated camera LCD, ignoring parking lines."""
from pathlib import Path
from time import time
from gd13my_countdown import GLYPHS


def camera_number(image):
    if image.size != (800, 480):
        return None
    def match(position, choices):
        cells = []
        for row in range(5):
            for col in range(3):
                x = round(51.5 + (position*4 + col + 0.5)*20.57)
                y = round(307.5 + (row+0.5)*18.2)
                bits = []
                for i in (-6, 0, 6):
                    for j in (-6, 0, 6):
                        rgb = image.getpixel((x+i, y+j))[:3]
                        if max(rgb)-min(rgb)<25:
                            bits.append(int(min(rgb)>150))
                if not bits or sum(bits)*2 == len(bits):
                    cells.append('?')
                else:
                    cells.append(str(int(sum(bits)*2>len(bits))))
        if cells.count('?') > 2:
            return None
        possible = [c for c in choices if all(a=='?' or a==b for a,b in zip(cells,GLYPHS[c]))]
        return possible[0] if len(possible)==1 else None

    if any(match(i,c) is None for i,c in enumerate('FRAME')):
        return None
    digits = [match(i,'0123456789') for i in (6,7,8)]
    if None not in digits and digits[0] in '012':
        return int(''.join(digits))
    return None


def lcd_pixels(size, frame):
    # GD13MY display.capture_rgb uses the same binary PPM as the Tk viewer.
    from PIL import Image
    width, height = size
    header = f'P6\n{width} {height}\n255\n'.encode('ascii')
    if size != (800, 480) or len(frame) != len(header)+width*height*3 or not frame.startswith(header):
        raise ValueError('Unexpected viewer frame encoding')
    return Image.frombytes('RGB', size, frame[len(header):])


def observe_lcd(base):
    class LCD(base):
        observed = ()
        polls_changed = 0

        def publish_frame(self):
            previous = self.last_frame
            super().publish_frame()
            if self.step!=3 or len(self.observed)>=2 or self.last_frame is previous:
                return
            stamp = time()
            self.polls_changed += 1
            frame = lcd_pixels(self.last_frame_size,self.last_frame)
            index = camera_number(frame)
            if index is not None and index not in self.observed:
                self.observed += (index,)
                self.record('scanout',captured=stamp,frame=index,changed=self.polls_changed)
                frame.save(Path(self.output).with_suffix(f'.rear{len(self.observed)}.png'))
    return LCD
