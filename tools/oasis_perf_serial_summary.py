"""Count selected stock serial markers, without exporting the raw serial log."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('serial', type=Path)
    args = parser.parse_args()
    text = args.serial.read_text(encoding='ascii', errors='replace')
    markers = ('I2C Read failed Slave addr=0x51', 'ReadEPS Error',
               'ID_READ_RTC COMMAND FAILED', 'navDelay', 'backupErrorReport_GpsReset', '[DrFish]', '[NAVI]',
               'BUTTON_PUSH_AGREE_ON', 'CMAP::APP_AGREE_NAVI2CUBIS()',
               'CMAP::OnHardKey_NAVIMENU()')
    print(json.dumps({'bytes': args.serial.stat().st_size, 'lines': len(text.splitlines()),
                      'counts': {marker: text.count(marker) for marker in markers},
                      'scope': 'Occurrences, not necessarily calls or independent failures'}, indent=2))


if __name__ == '__main__':
    main()
