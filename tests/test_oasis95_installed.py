"""Private installed-mode selection and history validation. No phone or device access."""
from unittest import TestCase
from unittest.mock import patch

from oasis90_drive import R14_TEST,R17_TEST,INSTALLED,WAITING,PHONE,PLANAR,PACKED,EXTERNAL
from oasis95_installed import select,validate,checked_app
from check_oasis95_stage import PANEL,DRIVER,NAV,RUN,receipt,VERSION
from check87_cycle import SEED


class Installed95(TestCase):
    def test_choice(self):
        self.assertEqual(select(R14_TEST,None),R14_TEST)
        self.assertEqual(select(R14_TEST,VERSION),R17_TEST)
        self.assertIn(R17_TEST,INSTALLED & WAITING & PHONE)
        self.assertNotIn(R17_TEST,PLANAR | PACKED | EXTERNAL)
        for mode,request in [('bt-status',VERSION),(R14_TEST,'R16'),(R14_TEST,'17')]:
            with self.assertRaises(ValueError):select(mode,request)

    def sample(self):
        from oasis92_inventory import side95
        app={p:bytes.fromhex(row['sha256']) for p,row in side95().items()}
        self.assertEqual(app[NAV].hex(),PANEL)
        data=receipt()
        phases=['install-prepared','install-applied','install-cold']
        for step in phases:
            data[step]=dict(pin=step,raw={'fixture':True})
        data['install-cold'].update(cold_menu=True,marker=None,overlay_sectors=[0,0,870],
                                    app_count=126,settings_count=18,media={'runs':[[14812,152767]]})
        return [SEED]+[(RUN/p/'writes.bin',p) for p in phases],app,data

    def test_boundary(self):
        js,app,r=self.sample()
        validate(js,app,r)
        for edit in ({DRIVER:bytes(32)},{NAV:bytes(32)},{'/unexpected':bytes(32)},
                     {next(k for k in app if k not in (DRIVER,NAV)):bytes(32)}):
            with self.assertRaises(ValueError):validate(js,app|edit,r)
        for step in [js[1:],js[::-1],js*2]:
            with self.assertRaises(ValueError):validate(step,app,r)
        for edit in ({'version':'A011-R16'},{'physical':True},{'pins':['wrong']},
                     {'rollback_pins':[]},{'profile':'base'}):
            with self.assertRaises(ValueError):validate(js,app,r|edit)
        for edit in ({'cold_menu':False},{'marker':'01'},{'raw':{}},{'app_count':125},
                     {'overlay_sectors':[0,1,0]},{'media':{'runs':[[14813,152767]]}}):
            with self.assertRaises(ValueError):
                validate(js,app,r|{'install-cold':r['install-cold']|edit})

    def test_missing_cold_receipt_never_uses_other_versions(self):
        with patch('oasis92_verify.digest',side_effect=FileNotFoundError),patch('check89_live.chain') as chain:
            with self.assertRaises(FileNotFoundError):checked_app()
            chain.assert_not_called()
