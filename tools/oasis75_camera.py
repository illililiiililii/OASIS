"""Capture the first ISP edges independently of AAP traffic. No guest writes."""
from copy import copy
from hashlib import sha256

from av9_lcd import camera_number, lcd_pixels
from gd13my_countdown import DURATION, FPS
from oasis74_camera import overlay_geometry73, state


# PC .061 GCF 674 fixture, visible pixels only, top to bottom. Never
# substitute this image or key into a guest buffer.
STOCK_KEY_PIXELS = 360777
STOCK_PRIMARY = 'e1112dd4a4768bce1ec95fac052b05944fd448ed57fd9ca6678e1ace4879d02c'


def key_count(display, run, proof=None):
    layout, _ = display.layout(display.active, run.contains_ram)
    if not layout or display.color_key is None or layout[1:3] != (800, 480):
        return None
    buf = run.cpu.mem_read(layout[0], layout[4])
    # Compare aligned RGB565 samples only. Cross-pixel byte hits are not keys.
    import array
    pixels = array.array('H')
    stride = layout[3]
    for offset in range(0, len(buf), stride):
        pixels.frombytes(buf[offset:offset+1600])
    if proof is not None:
        if len(pixels)!=800*480:
            raise ValueError('incomplete active primary')
        proof['primary565']=sha256(pixels).hexdigest()
    import sys
    if sys.byteorder != 'little':
        pixels.byteswap()
    return pixels.count(display.color_key)


class FirstField:
    def __init__(self, run, *, trace_frames=8):
        if trace_frames not in (8, 64):
            raise ValueError('invalid first field trace')
        self.trace_frames = trace_frames
        self.run = run
        self.base = run.rear_camera.frames
        self.seen = set()
        self.budget = 2 * trace_frames
        self.minimum_pairs = 0  # Offline observers can require a longer trace.

    def __call__(self, edge):
        run = self.run
        isp, display = run.rear_camera, copy(run.display)
        seq = isp.frames - self.base
        if not 1 <= seq <= self.trace_frames or not self.budget:
            return
        self.budget -= 1
        tick = run.clock_ticks()
        planes = overlay_geometry73(display, run.contains_ram)
        info, pixels = display.capture_rgb(run.cpu.mem_read, run.contains_ram)
        number = digest = None
        if pixels and (info['width'], info['height']) == (800, 480):
            number = camera_number(lcd_pixels((800, 480), pixels))
            digest = sha256(pixels[-1152000:]).hexdigest()
        proof = {}
        if getattr(getattr(run, 'args', None), 'ddi76', False) and len(planes) == 1:
            plane = planes[0]
            if plane['vid'] == 2 and plane['dest'] == [0, 0, 800, 480]:
                from PIL import Image
                raw = run.cpu.mem_read(plane['pa'], plane['span'])
                direct = display.convert_uyvy(raw, *plane['source'], plane['stride'], (800, 480))
                plain = copy(display)
                plain.uyvy = ()
                _, base = plain._capture_rgb(run.cpu.mem_read, run.contains_ram)
                proof = dict(video_number=camera_number(Image.frombytes('RGB', (800, 480), bytes(direct))),
                             video=sha256(direct).hexdigest(),
                             base=sha256(base[-1152000:]).hexdigest() if base else None)
        expected = isp.last_index % (DURATION * FPS)
        if number == expected:
            self.seen.add(number)
        run.record('camera75', edge=edge, tick75=tick, seq=seq, epoch=run.starts,
                   isp=state(isp), dma=isp.last_dma, planes=planes,
                   primary=display.layout(display.active, run.contains_ram)[0],
                   keys=key_count(display, run, proof), alpha=display.global_alpha, key=display.color_key,
                   asserted=isp.irq_pending(), status=isp.read(isp.IRQ_STATUS, 4),
                   expected=expected, number=number, rgb=digest, **proof)
        if edge == 'w1c' and seq >= self.minimum_pairs and len(self.seen) >= 2:
            isp.frame_observer = None


def acquisition(rows):
    """Additional PC proof only. Reject missing pairs, stale numbers and unsafe ranges."""
    from oasis74_camera import capturing
    black = sha256(bytes(800*480*3)).hexdigest()
    result = []
    start = pair = None
    for r in rows:
        if r['event'] == 'capture74' and r['edge'] == 'request':
            if start:
                raise ValueError('nested request')
            start = r
            seq = 0
            numbers = set()
            first = None
        elif r['event'] == 'camera75':
            if not start or r['epoch'] != start['epoch']:
                raise ValueError('orphan field')
            cam = r['isp']
            dma = r['dma']
            pa = int(dma['address'], 16)
            end = pa + dma['pitch'] * dma['height']
            if not (0x84000000 <= pa < end <= 0x84800000 and pa % 32 == 0
                    and dma['pitch'] == dma['clocks'] == 1440
                    and dma['height'] == 2*dma['field_lines'] == 576
                    and dma['field_offset'] == '0x249'
                    and capturing(pa, cam, r['planes'])):
                raise ValueError('unverified capture range')
            active = pair is None
            if (r['seq'] != seq+1 or r['edge'] != ('dma' if active else 'w1c')
                    or cam['frames'] != start['isp']['frames']+seq+1
                    or cam['irq'] != start['isp']['irq']+seq+int(not active)
                    or cam['rejected'] != start['isp']['rejected']
                    or r['asserted'] != active or r['status'] != (256 if active else 0)):
                raise ValueError('unpaired frame IRQ')
            if active:
                pair = r
                if not seq:
                    base = pa
                if pa != base:
                    raise ValueError('address changed')
            elif r['tick75'] < pair['tick75'] or pair['expected'] != r['expected'] or pa != base:
                raise ValueError('field changed')
            else:
                pair = None
                seq += 1
            if r['number'] is None:
                if numbers or r['rgb'] != black or r.get('keys', 0) != 0:
                    raise ValueError('unverified LCD')
            elif r['number'] != r['expected'] or not r.get('keys', 1):
                raise ValueError('stale LCD')
            elif ('primary565' in r or r.get('key')==0xf818) and (
                    r.get('key')!=0xf818 or r.get('keys')!=STOCK_KEY_PIXELS or
                    ('primary565' in r and r['primary565']!=STOCK_PRIMARY)):
                # The countdown is still legible if just the bottom 80
                # rows are black. Legacy traces only have the key count.
                raise ValueError('incomplete stock camera foreground')
            else:
                numbers.add(r['number'])
                if first is None:
                    first = r['tick75']
        elif r['event'] == 'clear' and start:
            if pair or len(numbers)<2 or r['numbers']<2:
                raise ValueError('missing acquisition evidence')
            result.append(dict(pairs=seq, numbers=sorted(numbers), pa=hex(base),
                               limit=hex(end), first_ticks=first-start['ticks']))
            start = None
    if start or not result:
        raise ValueError('incomplete rear trial')
    return result
