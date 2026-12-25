"""Offline A/B: drive the existing numbered source from the same CE timer as DDI."""
from emulate_gd13my import TIMER_HZ
from oasis79_media import Media, launch


class GuestCamera(Media):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        camera = self.rear_camera
        if camera.started is not None or camera.frames:
            raise RuntimeError("late camera clock change")
        camera.now = lambda: self.clock_ticks() / TIMER_HZ


if __name__ == "__main__":
    import sys
    paint = sys.argv[1:2] == ['--paint']
    if paint:
        del sys.argv[1]
    launch(GuestCamera, map65=21 if paint else 20)
