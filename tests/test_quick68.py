"""Exercise delayed home shortcuts with the actual ARM preprocessor."""

from struct import pack

import test_map_route65 as route

home = route.home


class Quick68(route.MapRoute66):
    trial = 5
    pin = "18c067152574fc9eb760477f38c0844b2b0984ecbd747a8829b1cfe698bc2453"

    def arm(self):
        f = self.f
        f.cpu.mem_write(f.state + 80, pack("<I", home.MAP))
        f.cpu.mem_write(f.state + 88, pack("<I", f.tick))

    def queued(self, msg):
        return self.f.msg(
            msg, 53, 32, preprocess=True, wparam=0x80000000 + (msg == 0x201)
        )[0]

    def test_pair(self):
        self.arm()
        self.assertEqual(self.queued(0x201), 0xAB520)
        self.assertEqual(self.queued(0x202), 0xAB520)
        self.assertEqual(self.queued(0x202), 0xABDF4)

    def test_orphan(self):
        self.arm()
        self.assertEqual(self.queued(0x202), 0xABDF4)

    def test_manual_before_dispatch(self):
        for msg in (0x201, 0x1F, 0x215):
            self.arm()
            self.f.msg(msg, 322, 350, preprocess=True)
            self.assertEqual(self.queued(0x201), 0xABDF4)
            self.assertEqual(self.queued(0x202), 0xABDF4)

    def test_camera_on_release(self):
        self.arm()
        self.assertEqual(self.queued(0x201), 0xAB520)
        self.f.camera = True
        self.assertEqual(self.queued(0x202), 0xABDF4)

    def test_expired(self):
        self.arm()
        self.f.tick += 1001
        self.assertEqual(self.queued(0x201), 0xABDF4)
