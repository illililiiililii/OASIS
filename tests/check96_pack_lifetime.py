"""Run the original long PC session and fault oracle with the new packing path."""
from unittest.mock import patch
import check95_lifetime
from test_planes96 import Device
from host92_video import VideoDevice


class Transfer(Device):
    def setUp(self):
        super().setUp()
        self.host.dispose()
        self.host=VideoDevice(self.guest,self.fixture,color=True,packed=True,plane_trial=True,
                              pack_trial=True,group_trial=True)


if __name__=='__main__':
    with patch.object(check95_lifetime,'Lifetime',Transfer):
        check95_lifetime.measure()
