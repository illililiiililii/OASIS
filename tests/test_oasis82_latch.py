import unittest
from gd13my_display import LcdDisplay, DISPC, CONTROL, GFX_BA0


class ShadowRegisters(unittest.TestCase):
    def test_model_go_without_vsync(self):
        lcd=LcdDisplay()
        lcd.write(DISPC+GFX_BA0,4,0x10000)
        lcd.write(DISPC+CONTROL,4,1)
        lcd.write(DISPC+GFX_BA0,4,0x20000)
        self.assertEqual(lcd.reg(GFX_BA0),0x20000)
        self.assertEqual(lcd.active[0],0x10000)
        lcd.write(DISPC+CONTROL,4,1|32)
        self.assertEqual(lcd.reg(CONTROL)&32,0)
        self.assertEqual(lcd.active[0],0x20000)
        self.assertEqual(lcd.reg(0x18),0)  # IRQSTATUS
