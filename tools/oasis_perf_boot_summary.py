"""Extract non-personal metrics from local stock boot probe results.

The emulator reports can contain serial output; this tool intentionally copies
only named counters and the probe's conditions, not the serial or disk image.
"""
import argparse
import json
import statistics
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('names', nargs='+')
    args = parser.parse_args()
    runs = []
    for name in args.names:
        probe = json.loads((args.directory / (name + '.probe.json')).read_text())
        report = json.loads((args.directory / (name + '.json')).read_text())
        runs.append({'name': name, 'probe': probe, 'stop': report.get('stop'),
                     'stock_map': report.get('stock_map'), 'guest_rtc': report.get('guest_rtc'),
                     'virtual_gps': report.get('virtual_gps'),
                     'lcd_capture': report['lcd_capture'],
                     'timer_irqs': report['timer_irqs'], 'idle_wakes': report['idle_wakes'],
                     'first_lcd_frame': report['wall_seconds_from_guest_init'].get('first_lcd_frame')})
    print(json.dumps({'runs': runs, 'median_wall_s': statistics.median(
        x['probe']['wall_s'] for x in runs)}, indent=2))


if __name__ == '__main__':
    main()
