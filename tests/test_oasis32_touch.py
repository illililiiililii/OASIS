"""OASIS ARM check for the native AA contact queue, independent of viewer input."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import test_ce_audio_preemption as arm


class ContactQueue(unittest.TestCase):
    @unittest.skipUnless(arm.CC.is_file(), 'ARM GNU required')
    def test_roll_and_release(self):
        src = arm.ROOT / 'src/ce'
        body = (src / 'ce_aa_native_display.cpp').read_text()
        header = (src / 'ce_aa_native_display.h').read_text()
        constants = header[header.index('enum { I30_TOUCH_EMPTY'):header.index('#ifdef __cplusplus')]
        reset = body[body.index('void reset_touch('):body.index('bool touch_visible(')]
        queue = body[body.index('void queue_touch('):body.index('void paint_status(')]
        with TemporaryDirectory() as work:
            path = Path(work) / 'touch.cpp'
            path.write_text(PRE + constants + reset + queue + CASES)
            arm.AudioPreemption.run_arm(self, path)


PRE = """
#include <stdint.h>
enum { wm_lbuttondown=0x201, wm_lbuttonup=0x202, wm_mousemove=0x200,
       I30_VIDEO_WIDTH=800, I30_VIDEO_HEIGHT=480 };
struct Projection {
    uint32_t touches[32], touch_position, touch_head, touch_count;
    bool touch_pressed, touch_reset;
};
"""
CASES = """
extern "C" int exercise() {
    Projection s = {};
    s.touch_head=30;
    queue_touch(&s,wm_lbuttondown,75);
    queue_touch(&s,wm_lbuttondown,75);
    for (int i=1; i<=200; ++i)
        queue_touch(&s,wm_mousemove,i);
    queue_touch(&s,wm_mousemove,200);
    queue_touch(&s,wm_lbuttonup,810);
    queue_touch(&s,wm_lbuttonup,810);
    if (s.touch_count!=4 || s.touch_pressed || s.touch_reset ||
        I30_TOUCH_ACTION(s.touches[30])!=I30_TOUCH_DOWN ||
        I30_TOUCH_X(s.touches[31])!=199 || I30_TOUCH_X(s.touches[0])!=200 ||
        I30_TOUCH_ACTION(s.touches[1])!=I30_TOUCH_UP || I30_TOUCH_X(s.touches[1])!=799) return 1;
    for (int i=0;i<13;++i) {
        queue_touch(&s,wm_lbuttondown,i);
        queue_touch(&s,wm_lbuttonup,i);
    }
    queue_touch(&s,wm_lbuttondown,120);
    queue_touch(&s,wm_mousemove,145);
    queue_touch(&s,wm_lbuttonup,165);
    if (s.touch_reset || s.touch_count!=32 || s.touch_pressed ||
        I30_TOUCH_ACTION(s.touches[29])!=I30_TOUCH_UP || I30_TOUCH_X(s.touches[29])!=165) return 2;
    reset_touch(&s);
    queue_touch(&s,wm_mousemove,200);
    queue_touch(&s,wm_lbuttonup,200);
    return s.touch_reset && !s.touch_count && !s.touch_pressed ? 0 : 3;
}
"""
