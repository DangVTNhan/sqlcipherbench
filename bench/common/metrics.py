import time
import json
import psutil
import threading
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any


@dataclass
class RunMetrics:
    wall_time_s: float
    cpu_mean: float
    rss_peak_mb: float
    extra: Dict[str, Any]


class Sampler:
    def __init__(self, interval: float = 0.2):
        self.interval = interval
        self.proc = psutil.Process()
        self.cpu_samples = []
        self.rss_peak = 0
        self._running = False
        self._thread = None

    def _loop(self):
        # prime CPU percent measurement
        self.proc.cpu_percent(interval=None)
        while self._running:
            cpu = self.proc.cpu_percent(interval=self.interval)
            self.cpu_samples.append(cpu)
            rss = self.proc.memory_info().rss
            self.rss_peak = max(self.rss_peak, rss)

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread is not None:
            self._thread.join()

    def to_metrics(self, wall_time_s: float, extra: Optional[Dict[str, Any]] = None) -> RunMetrics:
        cpu_mean = sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0.0
        return RunMetrics(
            wall_time_s=wall_time_s,
            cpu_mean=cpu_mean,
            rss_peak_mb=self.rss_peak / (1024 * 1024),
            extra=extra or {},
        )


class timed_run:
    def __init__(self, sampler: Sampler):
        self.sampler = sampler

    def __enter__(self):
        self.sampler.start()
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.t1 = time.perf_counter()
        self.sampler.stop()

    @property
    def elapsed(self):
        return self.t1 - self.t0


def dump_metrics(path: str, metrics: RunMetrics):
    with open(path, 'w') as f:
        json.dump(asdict(metrics), f, indent=2)

