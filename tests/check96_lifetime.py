"""Re-run the packed ARM teardown oracle with only the plane producer changed."""
from unittest.mock import patch

import check95_lifetime
from test_planes96 import Device


if __name__=='__main__':
    with patch.object(check95_lifetime,'Lifetime',Device):
        check95_lifetime.measure()
