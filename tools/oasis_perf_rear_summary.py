"""Summarize virtual rear handback evidence without exporting guest serial."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('runs', type=Path, nargs='+')
    args = parser.parse_args()
    rows = []
    for path in args.runs:
        info = json.loads((path / 'stream.json').read_text())
        events = info['reverse']['events']
        focus = next(item for item in events if item['event'] == 'focus-restored')
        row = info['observations'][3]
        picture = info['pictures'][3 + info['startup_retries']]
        ref = row.get('reference', {})
        raw = (path / 'virtual-phone.serial.log').read_bytes()
        rows.append({'run': path.name, 'verified': info.get('verified', False),
                     'usb_sha256': info['usb_sha256'], 'engine_sha256': info['engine_sha256'],
                     'stream_sha256': info['stream_sha256'], 'reverse_state': info['reverse']['state'],
                     'focus_restored_tick': focus['tick'], 'ack4_tick': row['ticks'],
                     'focus_to_ack4_ticks': row['ticks'] - focus['tick'],
                     'first_resume_rgb_sha256': row['rgb'], 'reference_rgb_sha256': ref.get('rgb'),
                     'rgb_is_zero': row['rgb'] == hashlib.sha256(bytes(800 * 480 * 3)).hexdigest(),
                     'planes': row['planes'], 'dsp_uyvy_sha256': picture.get('packed_sha256'),
                     'reference_uyvy_sha256': ref.get('uyvy'),
                     'camera_pattern_numbers': [x['number'] for x in events if x['event'] == 'camera-visible'],
                     'retry_messages_session': raw.count(b'VID23 overlay retry.'),
                     'camera_full_frame_hash_recorded': False})
    print(json.dumps({'scope': 'synchronous virtual DSP, synthetic rear patterns; retry messages '
                                'are whole-session counts, not necessarily ACK4-only', 'runs': rows}, indent=2))


if __name__ == '__main__':
    main()
