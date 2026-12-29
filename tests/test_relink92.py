"""Test all state transitions without accessing a real device or starting ADB."""
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import oasis92_relink as r

AUDIO="- Actual mode = MODE_NORMAL\nplayers:\n    piid:8 state:paused\n"
USB="current_functions=ACCESSORY\ncurrent_functions_applied=true\nconnected=true\nconfigured=true\nscreen_locked=false\n"


def phone(kind=r.ACCESSORY,address=2,port='1-1',storage=False):
    return SimpleNamespace(vendor=kind[0],product=kind[1],address=address,port=port,mass_storage=storage)


class Recovery(unittest.TestCase):
    def setUp(self):
        self.data={'getprop ro.product.manufacturer':'samsung',
                   'getprop sys.usb.state':'accessory,adb',
                   'svc usb getFunctions':'accessory','dumpsys audio':AUDIO,'dumpsys usb':USB}
        self.events=[]
        self.rows=[[phone()],[phone()],[phone(r.NORMAL,4)]]
        self.modes=['accessory','normal']

    def execute(self,**kwargs):
        def inventory():
            self.events.append('enumerate')
            return self.rows.pop(0)
        @contextmanager
        def server():
            self.events.append('open')
            def shell(*args):
                name=' '.join(args)
                self.events.append(name)
                if name=='svc usb setFunctions':
                    return ''
                return self.data[name]
            try:
                yield shell
            finally:
                self.events.append('closed')
        return r.recover(inventory,lambda:self.modes.pop(0),server,self.events.append,**kwargs)

    def test_success_after_one_request_releases_server_before_inventory(self):
        self.assertEqual(self.execute(),'returned')
        self.assertEqual(self.events.count('svc usb setFunctions'),1)
        self.assertEqual(self.events[-4:],['svc usb setFunctions',4,'closed','enumerate'])

    def test_standby_close_before_claim_or_switch(self):
        from unittest.mock import Mock
        for states in ([True],[False,True]):
            self.setUp()
            closing=Mock()
            closing.is_set.side_effect=states
            with self.assertRaises(r.Blocked):
                self.execute(closing=closing)
            self.assertNotIn('svc usb setFunctions',self.events)
            if len(states)==1:
                self.assertEqual(self.events,[])
            else:
                self.assertEqual(self.events[-1],'closed')

    def test_standby_suppresses_private_failure_details(self):
        from queue import SimpleQueue
        from threading import Event
        messages=SimpleQueue()
        for exc in [r.Blocked('장치 점유'),OSError('private')]:
            with patch.object(r,'run',side_effect=exc):
                r.for_standby(messages,Event())
            kind,note=messages.get_nowait()
            self.assertEqual(kind,'relink94')
            self.assertNotIn('private',note)
            if isinstance(exc,r.Blocked):
                self.assertEqual(note,'장치 점유')

    def test_normal_does_not_open_adb(self):
        self.rows=[[phone(r.NORMAL)]]
        self.modes=['normal']
        self.assertEqual(self.execute(),'ready')
        self.assertEqual(self.events,['enumerate'])

    def test_bad_topology(self):
        for devices in ([],[phone(port='1-2')],[phone(storage=True)],[phone((4,2))],
                        [phone(),phone(r.NORMAL,4,'1-3')],[phone(),phone()]):
            with self.assertRaises(r.Blocked):
                r.target(devices)

    def test_call_locked_or_unknown(self):
        for audio in ('','players:\n','Actual mode = MODE_NORMAL\n',
                      AUDIO.replace('NORMAL','IN_CALL'),AUDIO.replace('NORMAL','IN_COMMUNICATION'),
                      AUDIO.replace('paused','started'),AUDIO+AUDIO):
            self.assertFalse(r.quiet(audio,USB))
        for part in USB.splitlines():
            self.assertFalse(r.quiet(AUDIO,USB.replace(part,'')))
        self.assertFalse(r.quiet(AUDIO,USB+'screen_locked=true\n'))
        self.assertTrue(r.quiet(AUDIO,USB))
        self.assertTrue(r.quiet(AUDIO[2:],USB))

    def test_unexpected_ownership_cancels(self):
        self.rows[1]=[phone(address=5)]
        with self.assertRaises(r.Blocked):
            self.execute()
        self.assertEqual(self.events[-1],'closed')
        self.assertNotIn('svc usb setFunctions',self.events)

    def test_no_retry_on_stale_mode(self):
        self.rows[2]=[phone()]
        with self.assertRaises(r.Blocked):
            self.execute()
        self.assertEqual(self.events.count('svc usb setFunctions'),1)
        self.assertEqual(self.events.count('closed'),1)

    def test_unverified_inputs_close_without_switch(self):
        for field in tuple(self.data):
            self.setUp()
            self.data[field]=''
            with self.assertRaises(r.Blocked):
                self.execute()
            self.assertEqual(self.events[-1],'closed')
            self.assertNotIn('svc usb setFunctions',self.events)

    def test_usb_functions_streams(self):
        cmd=('adb','-d','shell','svc','usb','getFunctions')
        with patch.object(r.subprocess,'run') as run, \
             patch.object(r.subprocess,'CREATE_NO_WINDOW',0,create=True):
            for a,b in ((b'',b'accessory\r\n'),(b'accessory\n',b''),(b'accessory',b'')):
                run.return_value=SimpleNamespace(returncode=0,stdout=a,stderr=b)
                self.assertEqual(r.call(*cmd),'accessory')
                self.assertEqual(run.call_args.kwargs['stderr'],r.subprocess.PIPE)
            for rc,a,b in ((0,b'',b''),(1,b'',b'accessory'),(0,b'accessory',b'accessory'),
                           (0,b'accessory',b'warning'),(0,b'',b'accessory\nwarning'),
                           (0,b'mtp',b'accessory'),(0,b'',b'accessory,adb')):
                run.return_value=SimpleNamespace(returncode=rc,stdout=a,stderr=b)
                with self.assertRaises(r.Blocked):
                    r.call(*cmd)
            run.return_value=SimpleNamespace(returncode=0,stdout=b'',stderr=b'accessory')
            self.assertEqual(r.call('adb','shell','getprop','sys.usb.state'),'')
            self.assertEqual(run.call_args.kwargs['stderr'],r.subprocess.DEVNULL)

    def test_disconnect_status_requires_separate_verification(self):
        with patch.object(r.subprocess,'run',return_value=SimpleNamespace(returncode=255,stdout=b'')), \
             patch.object(r.subprocess,'CREATE_NO_WINDOW',0,create=True):
            self.assertEqual(r.call('unused',transition=True),'')
            with self.assertRaises(r.Blocked):
                r.call('unused')

    @unittest.skipUnless(r.sys.platform=='win32','Windows lock')
    def test_actual_byte_lock(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'phone.lock'
            path.write_bytes(b'')
            with r.ownership(path):
                with self.assertRaises(r.Blocked),r.ownership(path):
                    self.fail('shared lock')
            with r.ownership(path):
                self.assertEqual(path.stat().st_size,0)


if __name__=='__main__':
    unittest.main()
