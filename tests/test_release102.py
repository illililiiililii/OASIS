"""Both archive layouts must reject misplaced, duplicate and partial FAT returns."""
from copy import deepcopy
import json
from unittest import TestCase

from check101_release import check_geometry, DOC


class RestoreTail(TestCase):
    def test_exact_geometry(self):
        for second in (False,True):
            which='second' if second else 'first'
            proof=json.loads((DOC/f'rear101-release-{which}.json').read_bytes())['tail']
            check_geometry(proof,second)
            with self.assertRaises(AssertionError):
                check_geometry(proof,not second)
            for i,step in enumerate(proof['steps']):
                for name in ('cmd','sector','owner','copy','count','first','last','lfn','short'):
                    if name not in step:
                        continue
                    damaged=deepcopy(proof)
                    damaged['steps'][i][name]='foreign' if name=='owner' else -1
                    if name=='cmd' and i==0:
                        damaged['steps'][i][name]=proof['steps'][1]['cmd']
                    with self.assertRaises(AssertionError,msg=(which,i,name)):
                        check_geometry(damaged,second)
                for extra in ([],[step,step]):
                    damaged=deepcopy(proof)
                    damaged['steps'][i:i+1]=extra
                    with self.assertRaises(AssertionError):
                        check_geometry(damaged,second)
