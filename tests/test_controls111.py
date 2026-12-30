"""The new launcher has its own seed and does not acquire a phone by default."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from oasis90_drive import EDITIONS,PHONE,WAITING,settings_profile


class Settings(unittest.TestCase):
    def test_original_profiles_are_unchanged(self):
        with patch.dict(os.environ,OASIS_SETTINGS_UI=''):
            for k in EDITIONS:
                self.assertEqual(settings_profile(k),52 if k=='bt-status' else 50)

    def test_dedicated_controls_do_not_select_a_phone(self):
        root=Path(__file__).resolve().parents[1]
        cmd=(root/'OASIS91.cmd').read_text().splitlines()
        self.assertEqual(cmd[2:6],['if /i "%~1"=="bt-settings" goto phone',
            'call "%~dp0OASIS90.cmd" settings','exit /b %errorlevel%',':phone'])
        self.assertEqual(cmd[6],'call "%~dp0OASIS90.cmd" bt-settings')
        common=(root/'OASIS90.cmd').read_text().splitlines()
        for name,label,mode in [('settings','settings','enhanced'),('bt-settings','btsettings','status')]:
            self.assertIn('if /i "%~1"=="'+name+'" goto '+label,common)
            i=common.index(':'+label)
            self.assertEqual(common[i+1:i+3],['set "OASIS_SETTINGS_UI=controls"','goto '+mode])
        self.assertNotIn('enhanced',PHONE)
        self.assertIn('bt-status',WAITING)

    def test_legacy_trials_cannot_pick_up_settings(self):
        labs=['OASIS_PC52_'+k for k in ('REAR','PLANES','SCAN','GUIDE','PRESENT')]
        with patch.dict(os.environ,{k:'' for k in labs},OASIS_SETTINGS_UI='controls'):
            for k in EDITIONS:
                if k in ('enhanced','bt-status'):
                    self.assertEqual(settings_profile(k),63)
                else:
                    with self.assertRaises(ValueError):
                        settings_profile(k)
            for key in labs:
                with patch.dict(os.environ,{key:'trial'}):
                    with self.assertRaises(ValueError):
                        settings_profile('bt-status')
            with patch.dict(os.environ,OASIS_SETTINGS_UI='invalid'):
                with self.assertRaises(ValueError):
                    settings_profile('enhanced')
