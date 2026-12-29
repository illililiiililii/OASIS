"""Find desktop CPU hot spots in a separate no-phone PC50. Never touch a live guest."""
from collections import Counter
import json
from pathlib import Path
import sys
from threading import Event, Thread, get_ident
from time import monotonic
from check90_menu import Fast, run


class Sampled(Fast):
    def run_window(self, seconds):
        owner = get_ident()
        done = Event()
        top, stack, lines = Counter(), Counter(), Counter()

        def sample():
            while not done.wait(.011):
                frame = sys._current_frames().get(owner)
                keys = []
                while frame:
                    code = frame.f_code
                    key = Path(code.co_filename).name + '.' + code.co_name
                    if not keys:
                        top[key] += 1
                        lines[key + ':' + str(frame.f_lineno)] += 1
                    keys.append(key)
                    frame = frame.f_back
                stack.update(set(keys))

        start = monotonic()
        watcher = Thread(target=sample, daemon=True)
        watcher.start()
        try:
            return super().run_window(seconds)
        finally:
            done.set()
            watcher.join()
            result = dict(duration=round(monotonic()-start, 3), samples=top.total(),
                          top=top.most_common(50), stack=stack.most_common(50), lines=lines.most_common(80))
            with (self.output.parent/'sample92.json').open('x') as out:
                json.dump(result, out, indent=2)


if __name__ == '__main__':
    tag, = sys.argv[1:]
    if not tag.startswith('alone89mapSample92'):
        raise ValueError('fresh profile directory required')
    run(tag, candidate=50, trial=Sampled)
