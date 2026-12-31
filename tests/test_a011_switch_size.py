"""The private AOA composition cannot inherit measurements from another receiver."""
from copy import deepcopy
import unittest

from check_a011_r11_size import require_switch,reference,sizing13


class SwitchSize(unittest.TestCase):
    def setUp(self):
        self.usb=reference('r13-switch-event')
        self.auth=reference('r13-switch-auth')
        self.base=sizing13()
        self.hashes=self.usb['modules'].copy()

    def verify(self,record):
        require_switch(self.base,self.hashes,self.auth['sources'],record,self.auth)

    def test_baseline_and_unchanged_nav(self):
        self.verify(self.usb)
        for name in ('i30nav.dll','i30aa.exe'):
            old=self.hashes[name]
            self.hashes[name]='0'*64
            with self.assertRaises(AssertionError):
                self.verify(dict(self.usb,modules=self.hashes.copy()))
            self.hashes[name]=old
        self.hashes['i30usb.dll']=self.base['modules']['i30usb.dll']
        with self.assertRaises(AssertionError):
            self.verify(dict(self.usb,modules=self.hashes.copy()))

    def test_no_stale_or_missing_timeout(self):
        for what in ('repeat','progress','start','recovery','stop'):
            usb=deepcopy(self.usb)
            if what=='repeat':
                for k in ('before','after'):
                    usb[k][-1]=usb[k][19]
            elif what=='progress':usb['after'][1][3]=['Switch']
            elif what=='start':usb['after'][2][4]=True
            elif what=='stop':usb['after'][3][3]=['Failure']
            else:usb['fresh_followups_per_build']-=1
            with self.subTest(what=what),self.assertRaises(AssertionError):
                self.verify(usb)


if __name__=='__main__':
    unittest.main()
