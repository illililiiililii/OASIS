"""Negative controls of the long-run evidence parser, never guest evidence."""
import unittest
from oasis_inventory29 import verify, STEPS, ROM_SHA256


class Parser(unittest.TestCase):
    def setUp(self):
        self.raw=b'ERROR!!! '+b'\r\n'.join(STEPS)+b'\r\n'
        self.data=dict(stop='guest_stopped',rom_sha256=ROM_SHA256,stock_launcher=True,
                       compact_diska=True,virtual_recovery_input=False,
                       serial_capture=dict(truncated_bytes=0,total_bytes=len(self.raw),retained_bytes=len(self.raw)),
                       disk_write_errors=0,first_backing_error=None,settings_seed_sectors=0,
                       recovery_seed_sectors=0,update_seed_sectors=0,write_scope='volatile',
                       writable_lbas=[7997438,8128510],
                       overlay_lba_ranges=[[x,x] for x in (7997470,7998487,7999505,7999507)],
                       media=dict(write_outcomes=dict(started=5,completed=5)),
                       staged_usb=dict(files_verified=58,cluster_bytes=32768),
                       usb_storage=dict(scsi={'00':1,'12':1,'25':1,'28':1}),
                       ui_commands=[dict(command=c.split()) for c in
                         ('tap 25 467','tap 93 317','tap 190 348','tap 410 71','tap 18 12',
                          'tap 35 34','tap 110 71','tap 18 12','tap 35 34','stop')])

        self.data['ui_commands'][-1]['uart_offset']=len(self.raw)

    def test_stop_during_terminal_output(self):
        command=self.data['ui_commands'][-1]
        for n in (len(self.raw)-1,len(self.raw)+1):
            command['uart_offset']=n
            with self.assertRaises(AssertionError):
                verify(self.data,self.raw)
        command['uart_offset']=len(self.raw)
        self.data['serial_capture'].update(total_bytes=len(self.raw)+2,retained_bytes=len(self.raw)+2)
        self.assertTrue(verify(self.data,self.raw+b'\r\n')['inventory'])

    def test_log_scope(self):
        self.assertFalse(verify(self.data,self.raw)['restored'])
        for raw in (self.raw[:-1],self.raw+STEPS[-1],self.raw+b'inventory rejected',
                    b' '.join(reversed(STEPS)),self.raw.replace(STEPS[2],b'')):
            self.data['serial_capture'].update(total_bytes=len(raw),retained_bytes=len(raw))
            with self.assertRaises(AssertionError):
                verify(self.data,raw)

    def test_rejects_partial_or_non_record_terminal_markers(self):
        for raw in (self.raw[:-1], self.raw[:-2],
                    self.raw.replace(STEPS[1], b'echo: ' + STEPS[1]),
                    self.raw.replace(STEPS[-1], STEPS[-1] + b' (preview)'),
                    self.raw + b'OASIS inventory resource error\r\n'):
            self.data['serial_capture'].update(total_bytes=len(raw), retained_bytes=len(raw))
            self.data['ui_commands'][-1]['uart_offset'] = len(raw)
            with self.assertRaises(AssertionError):
                verify(self.data, raw)

    def test_disturbed_run(self):
        for key,value in [('first_backing_error',[1]),('update_seed_sectors',1),
                          ('overlay_lba_ranges',[[133118,133118]]),('virtual_recovery_input',True),
                          ('usb_storage',dict(scsi={'00':1,'12':1,'25':1,'28':1,'2a':1})),
                          ('stop','timeout')]:
            with self.assertRaises(AssertionError):
                verify(dict(self.data,**{key:value}),self.raw)
