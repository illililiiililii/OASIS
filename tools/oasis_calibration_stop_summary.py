"""Compare existing guest reports; endpoint PC is not a sampled hot path."""
import argparse
import json
from pathlib import Path


def summarize(path):
    raw = json.loads(path.read_text(encoding='utf-8-sig'))
    return {'name': path.stem, 'rom_sha256': raw['rom_sha256'], 'stop': raw['stop'],
            'fault': raw['fault'], 'pc': raw['pc'], 'pc_module': raw['pc_module'],
            'stop_context': raw['stop_context'], 'timer': raw['timer'],
            'timer_irqs': raw['timer_irqs'], 'idle_wakes': raw['idle_wakes'],
            'gptimer1': raw['mmio_devices']['GPTIMER1'], 'touch': raw['touch'],
            'lcd_capture': raw['lcd_capture']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', type=Path, nargs='+')
    args = parser.parse_args()
    print(json.dumps({'scope': 'whole-run counters, stop PC is one point not execution profile',
                      'runs': [summarize(p) for p in args.reports]}, indent=2))


if __name__ == '__main__':
    main()
