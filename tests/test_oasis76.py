import unittest
from types import SimpleNamespace as N
from unittest.mock import patch

from oasis76_lifetime import BASE, SIZE, CAM, Capture


class Phone76(unittest.TestCase):
    def test_port_selection_does_not_enroll_aoa(self):
        from oasis_live_phone import Samsung, PhonePort
        phone = Samsung.__new__(Samsung)
        rows = []
        phone.backend = N(devices=lambda: rows)
        with patch.object(PhonePort, '__init__', return_value=None):
            with self.assertRaises(ValueError):
                phone.__init__('auto')
            phone.__init__('1-2')
        def item(port='1-2', vendor=0x04e8, product=0x6860, storage=False):
            return N(port=port, vendor=vendor, product=product, mass_storage=storage)

        for rows in ([], [item('1-1')], [item(storage=True)], [item(), item()],
                     [item(vendor=0x18d1, product=0x2d01)], [item(product=0x1111)]):
            with self.assertRaises(ValueError):
                phone.require_normal()
        rows = [item()]
        phone.require_normal()
        self.assertFalse(phone.seen_samsung)
        rows = [item(vendor=0x18d1, product=0x2d01)]
        with self.assertRaises(ValueError):
            phone.backend.devices()
        aoa = rows
        rows = [item()]
        self.assertEqual(phone.backend.devices(), rows)
        rows = aoa
        self.assertEqual(phone.backend.devices(), aoa)

    def test_floor_is_not_signal(self):
        from oasis75_route import levels
        self.assertEqual(levels([1.e-9]*30)['above_90dbfs'], 0)
        self.assertEqual(levels([0., 1.e-9, .005, .1])['above_90dbfs'], 2)
        for p in ([], [float('nan')], [-1.0], [1.01]):
            with self.assertRaises(ValueError):
                levels(p)



def composition():
    from gd13my_display import LcdDisplay
    from gd13my_countdown import countdown_luma
    from hashlib import sha256
    import struct
    lcd = LcdDisplay()
    full = (479<<16) | 799
    lcd.active = (BASE,0,full,13,1601,1)
    camera = BASE+1536000
    lcd.uyvy = ((0,)*7,(camera,0,full,119,41,1,(475<<16)|699))
    lcd.color_key = 63512
    lcd.global_alpha = (255,255)
    raw = bytearray(b'\x80' * SIZE)
    raw[1::2] = countdown_luma(0,720,576)
    planes = {camera:bytes(raw)}
    def contains(pa,n):
        return pa in planes and n<=len(planes[pa])
    digests = []
    for fill in (0,lcd.color_key,0):
        planes[BASE] = (struct.pack('<H',fill)*800 + bytes(1600))*480
        info, pixels = lcd._capture_rgb(lambda pa,n: planes[pa][:n],contains)
        digests.append(sha256(pixels[-1152000:]).hexdigest())
    return digests


class Rear76(unittest.TestCase):
    def test_same_first_field_masked_only_by_primary(self):
        blank, visible, again = composition()
        self.assertEqual(blank,again)
        self.assertEqual(blank, '87b70eb78776e7b61f70a6fdbd06bddbfb7e877812b593071945976f73a89269')
        self.assertEqual(visible, 'e0f97eda145fa278a42096419051d390c35b4835c732aee63cb0d277d3f9595a')

    def test_late_frame_needs_lease_and_w1c_before_release(self):
        addr = BASE+1536000
        live = {i:(addr+i*SIZE,addr+(i+1)*SIZE,CAM) for i in range(3)}
        def send(op,n=0,irq=0,on=False,pa=addr,rows=576):
            bus.bus(dict(pa=pa,op=op,frames=n,irq=irq,on=on,
                         dma=dict(address=hex(pa),pitch=1440,height=rows,field_lines=288,
                                  field_offset='0x249')),live)
        bus=Capture()
        send('address',pa=addr+3*SIZE)
        with self.assertRaises(ValueError):
            send('pcr',on=True,pa=addr+3*SIZE)
        bus=Capture()
        send('address')
        send('pcr',on=True)
        with self.assertRaises(ValueError):
            send('store',1,on=True,rows=577)
        send('store',1,on=True)
        for action in (lambda: bus.release(addr),lambda: send('store',2,on=True),
                       lambda: send('address',1,on=True,pa=addr+SIZE)):
            with self.assertRaises(ValueError):
                action()
        send('irq-clear',1,1,True)
        with self.assertRaises(ValueError):
            bus.release(addr)
        send('pcr',1,1)
        bus.release(addr)
        del live[0]
        with self.assertRaises(ValueError):
            send('pcr',1,1,True)


class Route76(unittest.TestCase):
    def test_requires_simultaneous_music_route_focus_and_signal(self):
        from oasis75_route import evidence
        a = dict(music_route=['a2dp'],players=dict(media=1),focus=dict(media_focus=1))
        r = dict(android=a,streams=1,above_90dbfs=2)
        self.assertEqual(evidence(r),'concurrent')
        for data in (dict(music_route=['a2dp','speaker']),dict(players=None),
                     dict(focus=None),dict(players=dict(media=0)),dict(focus=dict(media_focus=0))):
            self.assertNotEqual(evidence(dict(r,android={**a,**data})),'concurrent')
        for data in (dict(streams=0),dict(above_90dbfs=1)):
            self.assertEqual(evidence({**r,**data}),'quiet')

    def test_refuse_accessory_before_polling(self):
        from oasis62_audio import before_projection
        with patch('oasis62_audio.invoke',return_value='accessory') as invoke:
            with self.assertRaises(ValueError),before_projection():
                self.fail('must not touch ADB')
            invoke.assert_called_once()


class Gap76(unittest.TestCase):
    @patch('oasis76_gap.ledger',return_value=dict(without_job=0,discarded_before_stop=0))
    def test_require_new_header_no_interruption_and_pcm_relief(self,checked):
        from oasis76_gap import after_relief
        def sample(added=(),first=1):
            rows = [(95,3,0,2),(2,3,0x8004,0),(91,4,7,2),(87,4,0,0),
                    (76,1,0,512),*added,(87,4,0,0),(95,3,1,first)]
            return after_relief([(i*1000000,i*32,*r,0,i) for i,r in enumerate(rows)])
        row,=sample()
        self.assertEqual((row['tail_ms'],row['grants'],row['read_bytes']),(4,2,512))
        self.assertFalse(sample(first=2))
        for mark in ((1,4,0x8002,0),(90,4,0,8),(91,4,8,9),(1,4,0x8001,0)):
            self.assertFalse(sample([mark]))
        checked.return_value['without_job']=1
        with self.assertRaises(ValueError):
            sample()
