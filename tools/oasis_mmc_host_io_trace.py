"""Optional observation of backing-file calls; never caches or substitutes data."""
from time import monotonic_ns, thread_time_ns


class HostIoTrace:
    def __init__(self, backing, *, capacity=50000, wall=monotonic_ns, cpu=thread_time_ns):
        self.backing, self.capacity, self.wall, self.cpu = backing, capacity, wall, cpu
        self.records = []
        self.dropped = self.observation_errors = 0

    def __getattr__(self, name):
        return getattr(self.backing, name)

    def _call(self, operation, args):
        start, start_cpu = self.wall(), self.cpu()
        success, length = False, None
        try:
            value = getattr(self.backing, operation)(*args)
            success = True
            if operation == 'read':
                length = len(value)
            return value
        finally:
            try:
                end, end_cpu = self.wall(), self.cpu()
                if len(self.records) >= self.capacity:
                    self.dropped += 1
                else:
                    self.records.append({'operation': operation, 'start_ns': start,
                                         'end_ns': end, 'thread_cpu_ns': end_cpu - start_cpu,
                                         'success': success,
                                         'requested_bytes': args[0] if operation == 'read' and args else None,
                                         'returned_bytes': length})
            except Exception:
                self.observation_errors += 1

    def seek(self, *args):
        return self._call('seek', args)

    def read(self, *args):
        return self._call('read', args)

    def report(self):
        return {'scope': 'host backing file seek/read wall and calling-thread CPU; not physical device latency',
                'capacity': self.capacity, 'dropped': self.dropped,
                'observation_errors': self.observation_errors, 'records': self.records}
