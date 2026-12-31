"""Guard each R4 UI path without starting a guest or mounting an image."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import check_a011_controls as panel
from check_a011_pair import R3
from check111_controls import Controls,TAGS,main


class Menu(unittest.TestCase):
    def test_wrong_session(self):
        args=dict(guest=Controls,home=True,renderer=64,route170=True,worker194=True,menu_a011=True)
        tag=TAGS[64]+panel.NUMBER
        with patch.object(panel,'receipts',side_effect=RuntimeError('check receipt')):
            for delta in (dict(guest=None),dict(home=False),dict(worker194=False),dict(art=1),
                          dict(voice199='Route205Packet'),dict(preferences166=object()),dict(menu_a011=1)):
                with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(tag,'retire','stages',**(args|delta))
            with self.assertRaisesRegex(ValueError,'isolated R4'):
                main(TAGS[64]+'1941','retire','stages',**args)
            with self.assertRaisesRegex(RuntimeError,'check receipt'):
                main(tag,'retire','stages',**args)

    def test_tuner_and_panel_cannot_cross(self):
        from check178_dmb import Notice,TAG
        from check137_dmb import Tuner
        args=dict(guest=Notice,home=True,renderer=64,route170=True,worker194=True,menu_a011=True)
        tag=TAG+panel.TUNER
        with self.assertRaisesRegex(ValueError,'reserved R4'):
            main(tag,'retire','stages',guest=Tuner,home=True,renderer=63)
        with patch.object(panel,'receipts',side_effect=RuntimeError('check receipt')):
            for delta in (dict(guest=Controls),dict(guest=Tuner),dict(renderer=63),
                          dict(route170=False),dict(worker194=False),dict(copy173=True)):
                with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(tag,'retire','stages',**(args|delta))
            for other in (TAG+'1781',TAGS[64]+panel.NUMBER,tag+'1'):
                with self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(other,'retire','stages',**args)
            with self.assertRaisesRegex(RuntimeError,'check receipt'):
                main(tag,'retire','stages',**args)

    def test_missing_and_foreign_receipt(self):
        with TemporaryDirectory() as tmp,patch.object(panel,'HOME',Path(tmp)):
            path=Path(tmp)/(panel.R4+'-enhanced-cycle1')
            path.mkdir()
            with self.assertRaisesRegex(ValueError,'cold boot required'):
                panel.receipts()
            for version,profile,physical in [(R3,'enhanced',False),(panel.R4,'base',False),
                                             (panel.R4,'enhanced',True)]:
                (path/'install-cold.json').write_text(json.dumps(dict(
                    version=version,profile=profile,physical=physical)))
                with self.assertRaises(AssertionError):
                    panel.receipts()

    def test_crossed_menu_inputs(self):
        meta=panel.record('enhanced',panel.R4)
        installed=panel.folder('enhanced',panel.R4)/'installed.json'
        app={k:bytes.fromhex(v) for k,v in json.loads(installed.read_bytes()).items()}
        proof=dict(seed=dict(pin='seed'),pins=meta['pins'])
        js=[(None,'seed')]
        for i,name in enumerate(('install-prepared','install-applied','install-cold')):
            proof[name]=dict(pin=str(i))
            js.append((panel.HOME/(panel.R4+'-enhanced-cycle1')/name/'writes.bin',str(i)))
        panel.guard(app,js,proof)
        for bad in (js[:-1],js[:1]+js[:0:-1],js[:-1]+[(js[-1][0],'wrong')]):
            with self.assertRaises(AssertionError):
                panel.guard(app,bad,proof)
        for k in (panel.DRIVER,panel.NAV,panel.AAC,panel.TARGET):
            with self.assertRaises(AssertionError):
                panel.guard(app|{k:bytes(32)},js,proof)


if __name__=='__main__':
    unittest.main()
