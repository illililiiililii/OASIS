from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from hashlib import sha256
import check_a011_r14_close as gate
from check_a011_cold_settle import expected_inputs


class Closing(TestCase):
    def test_paths_and_origin(self):
        for n,offset in ((1,0),(2,6)):
            for edition,profile in (('base','factory89'),('enhanced','candidate')):
                path=Path(__file__).resolve().parents[2]/f'Workspace/astra88/A011-R14-{edition}-cycle{n}'
                self.assertEqual(expected_inputs(path,profile),offset+3)
                self.assertEqual(expected_inputs(path,'rollback'),offset+6)
                with self.assertRaises(ValueError):
                    expected_inputs(path,'candidate' if edition=='base' else 'factory89')
                with self.assertRaises(ValueError):expected_inputs(path.parent/'other',profile)

    def clean(self,n):
        return dict(stop='guest_stopped',write_scope='volatile',disk_write_errors=0,error=None,
                    fault=None,first_backing_error=None,media=dict(write_outcomes=dict(started=n,completed=n)))

    def test_reject_marker_and_late_writes(self):
        steps=[dict(cmd=11+i,sector=7+i,owner=key,copy=i%2,count=1)
               for i,key in enumerate(('marker','marker','manager_backup_directory','manager_backup','manager_backup'))]
        report=self.clean(15)
        report['media']['recent_sector_writes']=[[24,gate.START+s['sector'],1,'started'] for s in steps]
        row=dict(marker=None,marker_delete=300,overlay_sectors=[12,0,0],
                 tail=dict(deleted=10,same_chain_as_old_exe=True,backup_clusters=1,steps=steps))
        with patch.object(gate,'terminal',return_value=125):
            self.assertEqual(gate.applied(report,b'',row)['post_marker'],5)
            for wrong in (row|dict(marker=1),row|dict(overlay_sectors=[12,1,0])):
                with self.assertRaises(ValueError):gate.applied(report,b'',wrong)
            for n in (10,14,16):
                report['media']['write_outcomes']=dict(started=n,completed=n)
                with self.assertRaises(ValueError):gate.applied(report,b'',row)
            report['media']['write_outcomes']=dict(started=15,completed=15)
            report['media']['recent_sector_writes'][-1][1]+=1
            with self.assertRaises(ValueError):gate.applied(report,b'',row)

    def test_stable_cut_must_match_last_completed_write(self):
        basic=dict(overlay_sectors=[0,0,10],marker=None,cold_menu=True,
                   settings_count=18,changed_from_user_snapshot=[gate.LOG])
        a=dict(ticks=100,writes=11,owned=520,sha256=sha256(b'final').hexdigest())
        marks=dict(menu_rendered=100,menu_event=99,settings_confirmed=1220,
                   settings_observations=[a,a|dict(ticks=1220)])
        report=self.clean(11)|dict(stock_menu=marks,usb_storage=None)
        with patch.object(gate,'settings',return_value=520):
            self.assertEqual(gate.cold(report,basic,b'final')['commands'],11)
            with self.assertRaises(ValueError):gate.cold(report,basic,b'changed')
            report['media']['write_outcomes']=dict(started=12,completed=12)
            with self.assertRaises(ValueError):gate.cold(report,basic,b'final')
            report['media']['write_outcomes']=dict(started=12,completed=11)
            with self.assertRaises(ValueError):gate.cold(report,basic,b'final')
