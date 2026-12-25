"""Pengukuran waktu dan memori satu pemanggilan algoritma."""

import time
import tracemalloc


def profile(function):
    if tracemalloc.is_tracing():
        tracemalloc.stop()
    tracemalloc.start()
    start = time.perf_counter()
    result = function()
    elapsed_ms = (time.perf_counter() - start) * 1000
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, round(elapsed_ms, 3), round(peak_bytes / (1024 * 1024), 3)
