"""Summarize saved boot probes and PNG calibration marks without a guest."""
import argparse
import json
from pathlib import Path
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('prefix', type=Path, nargs='+')
    args = parser.parse_args()
    result = []
    for prefix in args.prefix:
        report = json.loads(prefix.with_suffix('.json').read_text(encoding='utf8'))
        probe = json.loads(Path(str(prefix)+'.probe.json').read_text(encoding='utf8'))
        with Image.open(prefix.with_suffix('.png')) as image:
            image = image.convert('RGB')
            arms = [(172, 96), (148, 96), (160, 108), (160, 84)]
            corners = [(18, 18), (18, 461), (781, 461)]
            target = (image.size == (800, 480) and
                      all(image.getpixel(p) == (0, 0, 0) for p in arms) and
                      all(image.getpixel(p) == (255, 255, 255) for p in corners))
        result.append({'prefix': prefix.name, 'stop': report['stop'], 'touch': report['touch'],
                       'idle_wakes': report['idle_wakes'], 'pc': report['pc'],
                       'second_target_arms_black': target,
                       'events': [e for e in probe['events'] if e['event'] in
                                  ('guest-idle-without-consent', 'consent-pixels',
                                   'frame-changed-after-menu-ack')]})
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
