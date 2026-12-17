"""Opt in to the existing PC LCD snapshot reader for one viewer invocation.

All arguments and hardware models remain those of view_gd13my. This is an
experimental Windows-only path; the normal viewer stays unchanged.
"""
import view_gd13my as viewer
from oasis_perf_snapshot import install_snapshot_reader


def main():
    original = viewer.WindowedRun.__init__

    def init_with_snapshot(self, *args, **kwargs):
        original(self, *args, **kwargs)
        self._oasis_snapshot_reader = install_snapshot_reader(self)

    viewer.WindowedRun.__init__ = init_with_snapshot
    try:
        return viewer.main()
    finally:
        viewer.WindowedRun.__init__ = original


if __name__ == '__main__':
    main()
