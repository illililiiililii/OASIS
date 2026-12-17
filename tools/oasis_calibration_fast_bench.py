"""Compare confirmation detection on the synthetic composed LCD fixture."""
import json
from copy import copy
from time import perf_counter, process_time

from gd13my_display import CALIBRATION_POINTS
from test_oasis_calibration_fast import FastCalibration


def main():
    display = FastCalibration().make_display(16, True)
    # Without the composed capture the production method takes its original
    # per-pixel path on the exact same immutable scanout.
    legacy = copy(display)
    legacy._last_capture = None
    visited = set(CALIBRATION_POINTS)
    samples = []
    for repeat in range(5):
        for candidate in ((False, True) if repeat % 2 == 0 else (True, False)):
            wall, cpu = perf_counter(), process_time()
            results = [(display if candidate else legacy).calibration_contact(visited) for _ in range(30)]
            samples.append({'repeat': repeat, 'candidate': candidate,
                            'wall_s': perf_counter() - wall, 'cpu_s': process_time() - cpu,
                            'results': sorted({str(result) for result in results})})
    if len({tuple(row['results']) for row in samples}) != 1:
        raise ValueError('Calibration results differ')
    print(json.dumps({'scope': 'synthetic confirmation digest only; no guest',
                      'iterations': 30, 'samples': samples}, indent=2))


if __name__ == '__main__':
    main()
