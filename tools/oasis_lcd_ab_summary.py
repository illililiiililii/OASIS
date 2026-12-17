"""Summarize the six independent stock LCD comparison runs and PNG differences."""
import argparse
from itertools import combinations
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    names = ('a1', 'b1', 'b2', 'a2', 'a3', 'b3')
    required = ('consent-pixels', 'consent-spi-up', 'navi-step1-start', 'navi-step1-end',
                'navi-init-map-start', 'navi-init-map-section-end', 'consent-ack',
                'navigation-ready-log', 'menu-ack-log', 'frame-changed-after-menu-ack')
    targets = [[400, 240], [160, 96], [160, 384], [640, 384], [640, 96]]
    rows, inputs, conditions, images = [], [], [], {}
    for name in names:
        prefix = args.directory / ('lcd-ab-' + name)
        doc = json.loads(prefix.with_suffix('.probe.json').read_text(encoding='utf-8'))
        ev = {e['event']: e for e in doc['events']}
        if any(k not in ev for k in required) or doc['host_memory_abort']:
            raise ValueError(f'{name}: incomplete run')
        observed = [e['target'] for e in doc['events']
                    if e['event'] == 'calibration-target-observed' and e.get('target')]
        queued = [e for e in doc['events'] if e['event'] == 'calibration-contact-queued']
        if observed != targets or len(queued) != 6:
            raise ValueError(f'{name}: unexpected calibration inputs')
        config = dict(doc['conditions'])
        expected_cache = name[0] == 'b'
        if config.pop('cached_scanout_experiment') != expected_cache:
            raise ValueError(f'{name}: incorrect cache condition')
        if config.pop('legacy_calibration') == expected_cache:
            raise ValueError(f'{name}: incorrect calibration condition')
        conditions.append(config)
        inputs.append(doc['input'])
        with Image.open(prefix.with_suffix('.png')) as image:
            images[name] = image.convert('RGB')
            if image.size != (800, 480):
                raise ValueError(f'{name}: unexpected image size')
        t = lambda event: ev[event]['wall_s']
        rows.append({'run': name, 'consent_pixels_s': t('consent-pixels'),
                     'spi_up_to_step1_s': t('navi-step1-start') - t('consent-spi-up'),
                     'step1_s': t('navi-step1-end') - t('navi-step1-start'),
                     'initmap_s': t('navi-init-map-section-end') - t('navi-init-map-start'),
                     'menu_ack_frame_s': t('frame-changed-after-menu-ack'),
                     'process_cpu_s': doc['cpu_s'],
                     'min_available_bytes': doc['host_available_min_bytes'],
                     'guest_ticks_at_frame': ev['frame-changed-after-menu-ack']['ticks']})
    if any(item != inputs[0] for item in inputs[1:]) or any(item != conditions[0] for item in conditions[1:]):
        raise ValueError('uncontrolled input or configuration difference')
    differences = []
    for a, b in combinations(names, 2):
        delta = ImageChops.difference(images[a], images[b])
        full = delta.getbbox()
        delta.paste((0, 0, 0), (0, 63, 110, 100))  # Visible guest clock.
        differences.append({'a': a, 'b': b, 'full_bbox': full,
                            'outside_clock_bbox': delta.getbbox()})
    metrics = tuple(key for key in rows[0] if key != 'run')
    groups = {}
    for group in ('a', 'b'):
        selected = [row for row in rows if row['run'].startswith(group)]
        groups[group] = {key: {'median': median(r[key] for r in selected),
                               'min': min(r[key] for r in selected),
                               'max': max(r[key] for r in selected)} for key in metrics}
    result = {'scope': 'assisted stock guest, menu ACK then frame change; not proof of menu/home/FM',
              'baseline': 'legacy confirmation, no snapshot cache',
              'candidate': 'composed confirmation and snapshot cache',
              'inputs': inputs[0], 'shared_conditions': conditions[0], 'rows': rows, 'groups': groups,
              'clock_exclusion_xyxy': [0, 63, 110, 100], 'image_pairs': differences}
    with args.out.open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    main()
