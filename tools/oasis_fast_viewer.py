"""Opt-in Windows viewer using the experimentally validated LCD snapshot path.

All arguments and device behavior belong to the ordinary view_gd13my viewer.
This wrapper changes only LCD memory snapshot reuse for the one viewer run.
It does not enable guest start assists or change any hardware model.
"""
import view_gd13my as viewer
from oasis_perf_snapshot import install_snapshot_reader


def main():
    old_init = viewer.WindowedRun.__init__

    def init_with_snapshot(self, *args, **kwargs):
        old_init(self, *args, **kwargs)
        self._oasis_snapshot_reader = install_snapshot_reader(self)

    viewer.WindowedRun.__init__ = init_with_snapshot
    viewer.main()


if __name__ == '__main__':
    main()
