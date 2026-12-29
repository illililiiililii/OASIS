from pathlib import Path
import unittest
from oasis90_drive import viewport, touch


class Operator(unittest.TestCase):
    def test_launcher_menu(self):
        lines = (Path(__file__).resolve().parents[1] / 'OASIS90.cmd').read_text().splitlines()
        i, = [i for i, line in enumerate(lines) if line.startswith('choice /c 1234Q ')]
        self.assertEqual(lines[i+1:i+7], [
            'if errorlevel 5 exit /b', 'if errorlevel 4 goto pcm', 'if errorlevel 3 goto live',
            'if errorlevel 2 goto basic', 'if errorlevel 1 goto enhanced', 'exit /b 1'])
        for name in ['enhanced', 'basic', 'live', 'bt', 'reference', 'bt-idle', 'bt-pcm', 'bt-legacy', 'bt-fast', 'bt-ready', 'bt-uyvy', 'bt-rows', 'bt-guide', 'bt-status']:
            label, = [line for line in lines if line.startswith(f'if /i "%~1"=="{name}" goto ')]
            target = lines[lines.index(':' + label.split()[-1]) + 1]
            mode = {'bt': 'bt-pcm', 'bt-legacy': 'bt'}.get(name, name)
            self.assertTrue(target.endswith('tools\\oasis90_drive.py ' + mode))

    def test_native_and_scaled(self):
        self.assertEqual(viewport(800, 480), (0, 0, 800, 480))
        for size in [(677, 456), (800, 480), (1600, 900), (1001, 981)]:
            x, y, w, h = rect = viewport(*size)
            self.assertEqual(w*3, h*5)
            self.assertEqual(touch(rect, x, y, False), (0, 0))
            self.assertEqual(touch(rect, x+w//2, y+h//2, False), (400, 240))
            for u, v in [(x-1, y), (x, y-1), (x+w, y), (x, y+h)]:
                self.assertIsNone(touch(rect, u, v, False))
            self.assertEqual(touch(rect, x+w+500, y+h+100, True), (799, 479))

    def test_every_native_coordinate(self):
        r = viewport(800, 480)
        for x in range(800):
            for y in (0, 34, 390, 479):
                self.assertEqual(touch(r, x, y, False), (x, y))
        for y in range(480):
            self.assertEqual(touch(r, 142, y, True), (142, y))

    def test_bt_result_requires_open_receiver_and_active_route(self):
        from oasis90_drive import route_caption
        source = 'BT 음악  ·  USB 안내'
        for edition in ('bt-pcm','bt-fast','bt-ready','bt-uyvy','bt-rows','bt-guide','bt-status'):
            for opened in (False,None):
                initial = route_caption(edition,source,opened)
                self.assertEqual(route_caption(edition,source,opened,'recovered'),initial)
            for result in ('signal','quiet','recovered','protected','restore-error','changed'):
                self.assertEqual(route_caption(edition,'USB',True,result),'USB')
                label = route_caption(edition,source,True,result)
                self.assertTrue(label.endswith(' · USB 안내'))
                self.assertNotEqual(label,route_caption(edition,source,True))
        self.assertEqual(route_caption('bt',source,True,'signal'),source)
        self.assertEqual(route_caption('bt-ready',source,True,'quiet'),'BT 신호 없음 · USB 안내')
