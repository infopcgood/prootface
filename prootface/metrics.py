"""Bounded timings for software stages, not end-to-end photon latency."""
from collections import deque
import math
import threading
import time


def distribution(values):
    values = sorted(values)
    if not values:
        return dict(samples=0, mean_ms=None, p50_ms=None, p95_ms=None, max_ms=None)
    at = lambda q: values[max(0, math.ceil(q*len(values))-1)]
    return dict(samples=len(values), mean_ms=sum(values)/len(values),
                p50_ms=at(.5), p95_ms=at(.95), max_ms=values[-1])


class Metrics:
    def __init__(self, samples=240, window=5., clock=time.monotonic):
        self.clock, self.window, self.limit = clock, window, samples
        self.started = clock()
        self.lock = threading.Lock()
        self.timings, self.counts, self.events = {}, {}, {}

    def observe(self, name, milliseconds):
        if not math.isfinite(milliseconds) or milliseconds < 0:
            raise ValueError('Timing must be finite and nonnegative')
        with self.lock:
            self.timings.setdefault(name, deque(maxlen=self.limit)).append(milliseconds)

    def event(self, name):
        with self.lock:
            self.counts[name] = self.counts.get(name, 0)+1
            events = self.events.setdefault(name, deque(maxlen=4096))
            now = self.clock()
            events.append(now)
            while events and events[0] < now-self.window:
                events.popleft()

    def snapshot(self):
        with self.lock:
            now = self.clock()
            duration = min(self.window, max(0., now-self.started))
            rates = {key: sum(t >= now-self.window for t in times)/duration if duration else 0.
                     for key, times in self.events.items()}
            return dict(uptime_s=now-self.started, rate_window_s=duration,
                        counts=dict(self.counts), rates_hz=rates,
                        timings={key: distribution(value) for key, value in self.timings.items()})
