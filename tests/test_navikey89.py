"""Guards on the input driver only. No synthetic result counts as a CE pass."""
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch,Mock
from check89_navikey import (Navi,Guest,v,PARK,RESUME,CLOCK,HEADER,screen,
                             map_match,NAVIGATION_MENU_PACKET)
from PIL import Image


def ppm(img):
    return HEADER+img.tobytes()


def picture(n):
    img=Image.new('RGB',(800,480),'red')
    x=(n-1)*11
    img.paste('white',(x,16,x+64,48))
    return ppm(img)


class TestNavi(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        g=self.g=object.__new__(Navi)
        g.phone_port=SimpleNamespace(tls=object(),focus_history=[1],focus=1,
              acks=30,sent=30,pcm_stopped=True,guide_acks=12,in_flight=None,sent_au=66,
              steps=['discovery'],timing=[dict(keyframe=i%30==0) for i in range(42)],
              surfaces=[dict(ok=True)]*42)
        g.navigation_ready=True
        g.output=Path(tmp.name)/'test'
        g.uart=SimpleNamespace(output=b'I30_HOME enter\r\n')
        g.submit_input=Mock()
        g.tap=Mock()
        g.clock_ticks=Mock(return_value=100)
        g.route_begin()
        g.last_frame=ppm(g.home)

    def test_stale_or_incomplete_home_never_requests_resume(self):
        from check89_renderer import home_target
        base=self.g.home
        self.assertFalse(home_target(None,base))
        self.assertFalse(home_target(base,base))
        self.assertFalse(home_target(self.g.full,base))
        inactive=base.copy()
        inactive.paste('black',(553,10,776,50))
        self.assertFalse(home_target(inactive,base))
        inactive.paste('white',(592,14,704,28))
        # A bright patch alone can no longer stand in for the return label.
        self.assertFalse(home_target(inactive,base))
        from check89_navikey import DOC
        with Image.open(DOC/'oasis89/session89-button.png') as im:
            actual=im.convert('RGB')
        self.assertTrue(home_target(actual,base))
        damaged=actual.copy()
        r,g,b=actual.getpixel((632,24))
        damaged.putpixel((632,24),(r^1,g,b))
        self.assertFalse(home_target(damaged,base))
        actual.putpixel((0,0),(1,1,1))
        self.assertFalse(home_target(actual,base))

    def test_full_map(self):
        a=self.g.full
        b=a.copy()
        b.paste('red',CLOCK)
        self.assertTrue(map_match(b,a))
        b.putpixel((104,7),(0,0,0))
        self.assertFalse(map_match(b,a))
        self.assertIsNone(screen(ppm(a)[:-1]))

    @patch('builtins.print')
    @patch.object(v.WindowedRun,'publish_frame')
    @patch.object(Guest,'publish_frame')
    def test_route(self,*_):
        g=self.g
        p=g.phone_port
        g.last_frame=ppm(g.full)
        g.publish_frame()
        g.tap.assert_not_called()
        g.last_frame=ppm(g.home)
        for _ in range(3):g.publish_frame()
        g.tap.assert_called_once_with(664,30)
        g.last_frame=picture(29)
        g.inspect_projection()
        g.submit_input.assert_not_called()
        g.last_frame=picture(30)
        g.inspect_projection()
        g.submit_input.assert_called_once_with(NAVIGATION_MENU_PACKET,100)
        g.uart.output+=PARK
        g.last_frame=ppm(g.full)
        g.inspect_projection()
        self.assertIsNone(g.map_tick)
        p.focus=2
        p.focus_history.append(2)
        g.inspect_projection()
        g.clock_ticks.return_value+=v.GUEST_TICKS_PER_SECOND*450//1000
        g.inspect_projection()
        self.assertEqual(g.submit_input.call_count,1)
        g.clock_ticks.return_value+=1
        g.inspect_projection()
        self.assertEqual(g.submit_input.call_count,2)
        g.uart.output+=RESUME
        g.inspect_projection()
        self.assertEqual(p.frames,30)
        p.focus=1
        p.focus_history.append(1)
        g.inspect_projection()
        p.sent=p.acks=p.frames
        g.inspect_projection()
        self.assertEqual(g.phase,'picture')
        g.last_frame=picture(42)
        g.inspect_projection()
        self.assertTrue(g.route_end()['returned'])
        p.steps.append('discovery')
        self.assertFalse(g.route_end()['returned'])
        p.steps.pop()
        p.tls=object()
        self.assertFalse(g.route_end()['returned'])
