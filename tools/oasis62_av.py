"""Enhanced-only CE preview. Keep every native shot, control rectangle and sprite key."""
from hashlib import sha256
from struct import unpack_from

from PIL import Image, ImageOps
import oasis58_av as base
from retheme_gd13my_native_layout import ART, load_art, source_bitmap
from retheme_gd13my_remaining_ui import bitmap_words


SURFACE = '59b9487b8788a6892638ae565443a89bc539736a52241de56bac6351f1bbce9d'
DIGEST = '360c3cbc5609e8b636ca50d1f01c2cf4cf6b25b303877ba3c60988ab71859818'
# Consumer-owned captions in these strips are dark, even on pressed faces.
STRIPS = {123:230, 136:134, 137:160, 138:170, 139:180, 141:230, 544:134, 604:180}
PAPER = (
    ('#f5f9ff', '#dce9f7', '#b0cae4'),
    ('#9ed7ff', '#79b9e9', '#548fbf'),
    ('#c4cdd9', '#b6c1cf', '#a5b6c8'),
    ('#c9ecff', '#96d6ff', '#61bbfa'),
)
KEYS = (0, 0xf81f, 0xf818)
TUNER = (28, 29, 31, 37)
FOOTERS = (32, 33, 34, 35, 153, 156)
BODIES = (24, 26, 155, 167)


def gradient(size, top, bottom, border=None):
    face = ImageOps.colorize(Image.linear_gradient('L').resize(size), top, bottom)
    if border:
        face.paste(border, (0,0,size[0],1))
    return face


def resources(data):
    if sha256((ART/'surface.png').read_bytes()).hexdigest()!=SURFACE:
        raise ValueError('unreviewed native PNG')
    navy = load_art('surface', (800,480)).crop((0,80,800,407))
    # The radio uses separate strips, including two interchangeable center
    # assets. All four need the same row colors below the live FM readout.
    radio = gradient((1,327),'#1b3555','#0a1626')
    for n in TUNER:
        yield n, radio.resize((220 if n<30 else 290,327))
    for n in FOOTERS:
        yield n, gradient((800,73),'#142941','#0c192d','#476585')
    for n in BODIES:
        original = source_bitmap(data,n)
        # Keep native note and divider pixels in the music area.
        fill = Image.blend(navy,gradient(navy.size,'#142640','#0c1827'),0.38)
        if n in (26,155):
            mask = original.getchannel('B').point(lambda v: 255 if v>72 else 0)
            fill.paste(original,mask=mask)
        yield n,fill
    for n,width in STRIPS.items():
        strip = Image.new('RGB',(4*width,61))
        for state, colors in enumerate(PAPER):
            face = gradient((width,61),*colors)
            if state==3:
                face.paste('#258acf',(14,55,width-14,58))
            strip.paste(face,(state*width,0))
        yield n,strip
    # Empty DMB list. Keep the live station message and overlay in CE.
    notice = gradient((673,72),'#284562','#172e49','#6e9fc5')
    notice.paste('#89c8f7',(16,16,20,56))
    yield 497,notice
    # OEM volume text and protected red mute symbol are baked into this strip.
    # Change only dark blue backing; level and owner remain guest-controlled.
    original = source_bitmap(data,170)
    popup = gradient(original.size,'#1e3b5c','#0e2037','#7eb6e6')
    ink = original.getchannel('R').point(lambda v:255 if v>=65 else 0)
    popup.paste(original,mask=ink)
    yield 170,popup


def render(data):
    if not __debug__ or sha256(data).hexdigest()!=base.ART:
        raise ValueError('reviewed AV58 required')
    result = bytearray(data)
    index,count,start,shots = base.index_layout(data)
    sectors = set()
    for n, image in resources(data):
        pos = index+20*n
        guid = data[pos:pos+16]
        if not 0<=n<count or n in base.AV_CAMERA_RESOURCES or any(
                guid in shots[j] for j in base.AV_PROTECTED_SHOTS):
            raise ValueError('protected resource')
        offset = start + unpack_from('<I',data,pos+16)[0]
        first,last,w,h,stride = base.bitmap_layout(data,offset)
        if image.size!=(w,h):
            raise ValueError(f'geometry {n}')
        words = memoryview(result)[first:last].cast('H')
        pixels = bitmap_words(image)
        for y in range(h):
            for x in range(w):
                i = y*stride+x
                value = pixels[y*w+x]
                if words[i] not in KEYS and value not in KEYS:
                    words[i] = value
        sectors.update(range(first//512, (last+511)//512))
    return result,sectors


def overlay(fs, volume):
    """Use the original guarded COW writer, then amend only verified RGB565 sectors."""
    chain = base.overlay(fs,volume)
    base.verify(fs,chain)
    before = fs.readbytes(base.AV)
    after,sectors = render(before)
    if sha256(after).hexdigest()!=DIGEST:
        raise ValueError('unexpected AV62 pixels')
    size = fs.fs.bytes_per_cluster
    changed = 0
    for sector in sorted(sectors):
        start = sector*512
        data = after[start:start+512]
        if data == before[start:start+512]:
            continue
        i,offset = divmod(start,size)
        address = fs.fs.get_data_cluster_address(chain[i])+offset
        volume.seek(address)
        if volume.read(len(data))!=before[start:start+512]:
            raise ValueError('AV62 sector changed')
        volume.seek(address)
        if volume.write(bytes(data))!=len(data):
            raise IOError('short AV62 write')
        changed += 1
    print('AV62',changed,'sectors over AV58',flush=True)
    return chain


def verify(fs, chain):
    if base.layout(fs)!=chain or sha256(fs.readbytes(base.AV)).hexdigest()!=DIGEST:
        raise ValueError('AV62 placement or readback changed')
