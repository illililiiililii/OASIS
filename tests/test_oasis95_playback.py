import unittest
from oasis95_playback import playback_windows


def sample(t, active=1, bt=False, ce=0):
    return dict(begin=t, end=t+1, android=dict(players=dict(media=active)),
                concurrent=bt, levels=dict(bt_out=int(bt), ce_out=ce))


class Playback(unittest.TestCase):
    def test_stationary_lcd_is_not_a_pass(self):
        data = [sample(t, bt=True) for t in range(3)]
        row, = playback_windows(data, [-1, 3], 'bt')['windows']
        self.assertEqual(row['output_samples'], 3)
        self.assertEqual(row['output_with_lcd_samples'], 0)
        self.assertEqual(row['longest_without_observed_change_s'], 3)

    def test_delayed_usb_signal_is_not_playback(self):
        data = [sample(0), sample(1, 0, ce=20), sample(2, ce=4)]
        observation = playback_windows(data, [0, 1, 2, 2.5, 3], 'usb')
        a, b = observation['windows']
        self.assertEqual(observation['inactive_ce_output_samples'], 1)
        self.assertEqual((a['output_samples'], a['lcd_changes']), (0, 1))
        self.assertEqual((b['output_with_lcd_samples'], b['lcd_changes']), (1, 2))

    def test_missing_samples_and_unsampled_edges(self):
        data = [sample(0), sample(1.1, bt=True), sample(5, bt=True)]
        a, b = playback_windows(data, [0.3, 1.04, 3, 6], 'bt')['windows']
        self.assertEqual((a['lcd_changes'], a['output_with_lcd_samples']), (1, 0))
        self.assertEqual((b['span_s'], b['lcd_changes']), (1, 0))

    def test_invalid_level_is_not_silence(self):
        with self.assertRaises(ValueError):
            playback_windows([sample(0, ce=-1)], [], 'usb')

    def test_ambiguous_timeline(self):
        for rows, times in (([sample(0), sample(0.8)], []), ([sample(float('nan'))], []),
                            ([], [4, 3]), ([], [float('inf')])):
            with self.assertRaises(ValueError):
                playback_windows(rows, times, 'usb')
