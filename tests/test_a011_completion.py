from io import BytesIO
from unittest import TestCase

from check_a011_completion import START, RES, FAT, terminal, cuts
from oasis27_trace import HEADER


class Completion(TestCase):
    def test_installer(self):
        points=dict(marker_delete_return=dict(ticks=123,r0='0x1'),
                    apply_completion_status=dict(ticks=456),
                    apply_common_return_one=dict(ticks=789,r0='0x1'))
        report=dict(stop='guest_stopped',write_scope='volatile',disk_write_errors=0,
                    error=None,fault=None,first_backing_error=None,native_installer=points)
        done=b'[INSTALL] upgrade: completed...'
        self.assertEqual(terminal(report,done,123),666)
        for change in (dict(stop='timeout'),dict(disk_write_errors=1),dict(fault='io'),
                       dict(first_backing_error='disk'),dict(error='early exit')):
            with self.assertRaises(ValueError):terminal(report|change,done,123)
        for text in (b'',done*2):
            with self.assertRaises(ValueError):terminal(report,text,123)
        with self.assertRaises(ValueError):terminal(report,done,122)
        points['apply_common_return_one']['r0']='0x0'
        with self.assertRaises(ValueError):terminal(report,done,123)

    def test_late_fat_and_marker_are_not_commit_points(self):
        area=RES+2*FAT
        pre=bytearray((area+2)*512)
        log=[]
        steps=[]
        def append(k,owner=None,**fields):
            n=len(log)+1
            log.append(HEADER.pack(n,START+k,1)+bytes(512))
            if owner:steps.append(dict(cmd=n,sector=k,owner=owner,**fields))
        append(area)
        for i in range(10):
            if i==1:append(area+1,'manager_backup_directory')
            for copy in (0,1):
                k=RES+copy*FAT+i
                pre[512*k]=1
                append(k,'marker' if not i else 'manager_backup',count=1,copy=copy)
        def run(records,backup=9):
            return cuts(pre.copy(),BytesIO(b''.join(records)),
                        dict(steps=steps,deleted=1,backup_clusters=backup))
        observed=run(log)
        self.assertTrue(observed[-1]['tail_closed'])
        self.assertEqual(sum(x['fats_equal'] for x in observed[:-1]),11)
        for n in range(1,len(log)):
            with self.assertRaises(ValueError):run(log[:n])
        with self.assertRaises(ValueError):run(log,10)
        with self.assertRaises(ValueError):run(log+[HEADER.pack(23,START+area,1)+bytes(512)])
        with self.assertRaises(ValueError):run(log[:-1]+[log[-1][:-1]+b'X'])
        with self.assertRaises(ValueError):run(log[:-1]+[log[-2]])
