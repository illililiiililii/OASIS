import unittest
from fm122_fixture import Presets,VirtualRadio,FM1,STATIONS


class Radio(unittest.TestCase):
    def test_only_private_preset_reply(self):
        tuner=VirtualRadio()
        req=bytes.fromhex('81 02 4a 81')
        p=Presets(tuner)
        self.assertIsNone(tuner.receive(req))
        packet=p.receive(req)
        self.assertEqual(packet[:4],bytes.fromhex('81 3f 5a 81'))
        self.assertEqual(len(packet),packet[1]+2)
        self.assertEqual(tuple((875+x)*10+5*((packet[10]>>i)&1)
                               for i,x in enumerate(packet[4:10])),tuple(x//10 for x in STATIONS))
        self.assertEqual(packet[10:],bytes(55))
        self.assertEqual((tuner.revision,tuner.status_reports,p.reports),(0,0,1))

    def test_selection_and_other_bands(self):
        tuner=VirtualRadio()
        p=Presets(tuner)
        for i in (3,2,0,1,4,5):
            reply=p.receive(bytes([FM1,2,0x2a,i]))
            self.assertEqual(reply[2:4],bytes([0x59,FM1]))
            self.assertEqual(87500+100*reply[4],STATIONS[i])
        self.assertEqual((tuner.frequencies[0x71],tuner.frequencies[0x82]),(999,101100))
        self.assertEqual(p.choices,[3,2,0,1,4,5])
        self.assertEqual(p.receive(bytes.fromhex('81 02 49 81'))[4],205)

    def test_no_inferred_state(self):
        r=VirtualRadio()
        p=Presets(r)
        for request in ['81 02 4a','81 02 4a 82','81 02 2a 06','81 02 2a 00 00',
                        '82 02 2a 01','71 02 4a 71','81 02 2b 05']:
            self.assertIsNone(p.receive(bytes.fromhex(request)))
        r.select(0x82)
        self.assertIsNone(p.receive(bytes.fromhex('81 02 2a 00')))
        self.assertIsNone(p.receive(bytes.fromhex('81 02 4a 81')))
        self.assertEqual((r.status_reports,p.reports,p.choices),(0,0,[]))
        with self.assertRaises(ValueError):
            Presets(object())
