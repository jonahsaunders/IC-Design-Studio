"""Local, optional task timing. A stopwatch cannot grant acceptance credit."""
from time import monotonic


class Stopwatch:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.active = None
        self.records = {}

    def start(self, key, package):
        if self.active is not None:
            raise ValueError('Stop the current task first.')
        if not package:
            raise ValueError('Identify the package before starting a task.')
        self.active = key
        self.records.setdefault(key, []).append(dict(package_sha256=package['sha256']))
        self.started = self.clock()

    def elapsed(self):
        if self.active is not None:
            return round(max(0,self.clock()-self.started),3)

    def stop(self):
        if self.active is None:
            raise ValueError('Choose a task and start the timer first.')
        sample = self.records[self.active][-1]
        sample['seconds'] = self.elapsed()
        self.active = None
        return sample
