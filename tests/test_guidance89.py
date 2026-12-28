from pathlib import Path
import unittest
from check89_guidance import eligible,Image,COMMANDS

HERE=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis89'


class Shortcut(unittest.TestCase):
    def test_two_deliberate_actions(self):
        self.assertEqual(list(COMMANDS.values()).count('89 148'),2)
        self.assertEqual([COMMANDS[n] for n in (14,17)],['720 422']*2)
        self.assertEqual([COMMANDS[n] for n in (13,16)],['142 34']*2)

    def test_blank_footer_and_wrong_label_rejected(self):
        with Image.open(HERE/'session89-button.png') as im:
            self.assertTrue(eligible(14,im))
            self.assertTrue(eligible(17,im))
            self.assertFalse(eligible(15,im))
            blank=im.copy()
            blank.paste((8,18,40),(656,369,783,463))
            self.assertFalse(eligible(14,blank))
            self.assertFalse(eligible(17,blank))

    def test_distinct_guidance_states_and_unchanged_legacy_gate(self):
        from check89_quick_report import direct_comparison
        for label,n in [('stop',15),('resume',18)]:
            with Image.open(HERE/('quick89-'+label+'.png')) as im:
                self.assertTrue(eligible(n,im))
                self.assertFalse(eligible(33-n,im))
        old=direct_comparison('stopped, resumed, restored pixels 16 19 3238',
                              ['quick89 summary 0 0 0 0 0 0 0 0 0'])
        self.assertFalse(any(old.values()))

    def test_unrouted_map_never_issues_stop(self):
        with Image.open(HERE/'session89-keys.png') as im:
            for seq in (13,14,15,17,18,19):
                self.assertFalse(eligible(seq,im))
            self.assertFalse(eligible(16,im.crop((0,0,799,480))))
