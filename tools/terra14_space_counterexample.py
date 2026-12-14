"""Show that a single-largest-run filter does not prove every file contiguous."""
from itertools import product
import json
from av13_space import screen

extents = [5] * 4 + [1] * 10
files = [4] * 5
# Four clusters cannot fit any one-cluster extent. Exhaust all placements
# into the only four candidate extents, not the real OEM allocator.
feasible = any(all(sum(files[i] for i, b in enumerate(assignment) if b == j) <= capacity
                   for j, capacity in enumerate(extents))
               for assignment in product(range(4), repeat=len(files)))
print(json.dumps(dict(extents=extents, files=files, screening=screen(extents, files),
                      every_file_contiguous_feasible=feasible), indent=2))
