"""Summarize consent input stages without exporting raw guest serial text."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('names', nargs='+')
    args = parser.parse_args()
    rows = []
    for name in args.names:
        probe = json.loads((args.directory / (name + '.probe.json')).read_text())
        report = json.loads((args.directory / (name + '.json')).read_text())
        serial = (args.directory / (name + '.serial.log')).read_text(encoding='ascii', errors='replace')
        events = {event['event']: event for event in probe['events']}

        def delta(start, end, field='wall_s'):
            if start not in events or end not in events:
                return None
            return events[end][field] - events[start][field]

        rows.append({'name': name, 'conditions': probe['conditions'], 'events': probe['events'],
                     'queue_to_down_s': delta('consent-touch-queued', 'consent-spi-down'),
                     'down_to_up_s': delta('consent-spi-down', 'consent-spi-up'),
                     'up_to_app_log_s': delta('consent-spi-up', 'consent-ack'),
                     'up_to_app_log_ticks': delta('consent-spi-up', 'consent-ack', 'ticks'),
                     'virtual_gps': report.get('virtual_gps'), 'guest_rtc': report.get('guest_rtc'),
                     'stock_map': report.get('stock_map'), 'stop': report.get('stop'),
                     'reset_log_count': serial.count('backupErrorReport_GpsReset'),
                     'rtc_i2c_error_strings': serial.count('I2C Read failed Slave addr=0x51'),
                     'peak_rss_bytes': probe.get('peak_rss_bytes')})
    print(json.dumps({'scope': 'Emulator diagnostic; guest SPI consumption is not application acceptance; '
                                'guest timer may jump during WFI; serial counts are substrings',
                      'runs': rows}, indent=2))


if __name__ == '__main__':
    main()
