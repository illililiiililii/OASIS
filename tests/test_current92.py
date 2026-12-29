"""Exercise the actual queued panel handler without any USB or radio output."""
from queue import SimpleQueue
from types import SimpleNamespace
import unittest

from gd13my_camera import CameraIsp
from gd13my_mmio import MicomCdp,OmapUart
from gd13my_radio import VirtualRadio
from view_gd13my import WindowedRun


class CurrentMedia(unittest.TestCase):
    def setUp(self):
        self.radio=VirtualRadio()
        self.micom=MicomCdp(OmapUart(),radio=self.radio)
        self.guest=SimpleNamespace(controls=SimpleQueue(),messages=SimpleQueue(),
                                   navigation_ready=True,micom=self.micom,
                                   vehicle_sensors=None,rear_camera=CameraIsp())

    def send(self,value='current-av'):
        self.guest.controls.put(value)
        self.assertTrue(WindowedRun.service_panel(self.guest))
        self.assertFalse(WindowedRun.service_panel(self.guest))

    def test_one_av_display_request_with_or_without_a_station(self):
        for i,band in enumerate((0x81,0x82,0x71,None)):
            with self.subTest(band=band):
                self.radio.selected=band is not None
                if band:
                    self.radio.select(band)
                before=(self.radio.selected,self.radio.band,dict(self.radio.frequencies))
                self.send()
                self.assertEqual(bytes(self.micom.uart.input),bytes((0x16,i,0xe0,2,0x1b,3,0xfa^i)))
                self.assertEqual((self.radio.selected,self.radio.band,self.radio.frequencies),before)
                self.micom.uart.input.clear()

    def test_reverse_has_priority_and_no_deferred_command(self):
        self.send(('reverse',True))
        self.assertTrue(self.micom.rear_view_active)
        self.micom.uart.input.clear()
        self.send()
        self.assertFalse(self.micom.uart.input)
        self.send(('reverse',False))
        self.assertFalse(self.micom.rear_view_active)
        self.micom.uart.input.clear()
        camera=self.guest.rear_camera
        camera.write(camera.PCR,4,camera.CAPTURE_ON)
        self.send()
        self.assertFalse(self.micom.uart.input)
        camera.write(camera.PCR,4,0)
        camera.started=0
        self.send()
        self.assertFalse(self.micom.uart.input)
        camera.started=None
        self.assertFalse(WindowedRun.service_panel(self.guest))
        self.send()
        self.assertEqual(len(self.micom.uart.input),7)

    def test_startup_and_held_source(self):
        self.guest.navigation_ready=False
        self.send()
        self.guest.navigation_ready=True
        self.send(('dmb',True))
        self.send()
        self.assertFalse(self.micom.uart.input)
        self.send(('dmb',False))
        self.assertEqual(len(self.micom.uart.input),14)
        self.assertEqual(bytes(self.micom.uart.input)[4:6],b'\x14\xb8')

    def test_lab_ipod_remains_explicit(self):
        self.guest.rear_camera=None
        self.send(('media',True))
        self.send(('media',False))
        self.assertEqual(bytes(self.micom.uart.input)[4:6],b'\x14\xa5')
        self.assertEqual(len(self.micom.uart.input),14)
