"""WinCE touch input. Preserve all edges, coalesce unconsumed pointer motion only."""
from queue import Queue


class TouchQueue(Queue):
    def __init__(self):
        super().__init__()
        self.trailing_motion = False

    def _put(self, item):
        # Queue holds the same mutex for _put and _get. Keep repeated
        # calibration and stock debounce samples separate from OS motion.
        self.trailing_motion = False
        super()._put(item)

    def _get(self):
        item = super()._get()
        if not self.queue:
            self.trailing_motion = False
        return item

    def move(self, pos):
        with self.not_full:
            sample = (*pos, True)
            if self.trailing_motion:
                self.queue[-1] = sample
            else:
                super()._put(sample)
                self.unfinished_tasks += 1
                self.trailing_motion = True
                self.not_empty.notify()

    def press(self, pos, projected):
        # Like NativeMenuVideoRun.tap, do not start a second AA contact
        # when the SPI consumer has already timed out the first down.
        for _ in range(1 if projected else 6):
            self.put((*pos, True))

    def release(self, pos):
        self.put((*pos, False))
