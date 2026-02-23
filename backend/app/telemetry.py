"""In-memory telemetry store — thread-safe via deque copies."""

import time
from collections import Counter, deque
from datetime import datetime, timezone
from typing import Any

# Thread-safe stores (deque operations on both ends are thread-safe in CPython)
latency_deque: deque[float] = deque(maxlen=10_000)
query_log: deque[dict[str, Any]] = deque(maxlen=10_000)
zero_result_count: list[int] = [0]  # mutable single-element list
total_count: list[int] = [0]


def record_search(
    query: str,
    latency_ms: float,
    result_count: int,
    timestamp: float | None = None,
) -> None:
    """Record a search event. Called from BackgroundTask (thread)."""
    ts = timestamp or time.time()
    latency_deque.append(latency_ms)
    query_log.append({"query": query, "latency_ms": latency_ms, "ts": ts, "results": result_count})
    total_count[0] += 1
    if result_count == 0:
        zero_result_count[0] += 1


def get_percentiles() -> dict[str, float]:
    """Return p50/p95/p99 latency from a snapshot of the deque."""
    snap = sorted(latency_deque)  # copy — avoids race with concurrent appends
    n = len(snap)
    if n == 0:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
    return {
        "p50": snap[int(n * 0.50)],
        "p95": snap[int(n * 0.95)],
        "p99": snap[min(int(n * 0.99), n - 1)],
    }


def get_top_queries(k: int = 10) -> list[dict[str, Any]]:
    """Return the top-k most frequent queries."""
    queries = [entry["query"] for entry in query_log]
    counter = Counter(queries)
    return [{"query": q, "count": c} for q, c in counter.most_common(k)]


def get_query_volume_per_minute(window_minutes: int = 60) -> list[dict[str, Any]]:
    """Return query counts bucketed by minute for the last `window_minutes` minutes."""
    now = time.time()
    cutoff = now - window_minutes * 60
    buckets: Counter[str] = Counter()
    for entry in query_log:
        if entry["ts"] >= cutoff:
            minute = datetime.fromtimestamp(entry["ts"], tz=timezone.utc).strftime("%Y-%m-%dT%H:%M")
            buckets[minute] += 1
    return [{"minute": m, "count": c} for m, c in sorted(buckets.items())]


def get_latency_over_time(window_minutes: int = 60) -> list[dict[str, Any]]:
    """Return p50/p95 latency per minute for the last `window_minutes` minutes."""
    now = time.time()
    cutoff = now - window_minutes * 60
    buckets: dict[str, list[float]] = {}
    for entry in query_log:
        if entry["ts"] >= cutoff:
            minute = datetime.fromtimestamp(entry["ts"], tz=timezone.utc).strftime("%Y-%m-%dT%H:%M")
            buckets.setdefault(minute, []).append(entry["latency_ms"])

    result = []
    for minute in sorted(buckets):
        lats = sorted(buckets[minute])
        n = len(lats)
        result.append(
            {
                "minute": minute,
                "p50_ms": lats[int(n * 0.50)],
                "p95_ms": lats[min(int(n * 0.95), n - 1)],
                "count": n,
            }
        )
    return result


def get_zero_result_rate() -> float:
    total = total_count[0]
    if total == 0:
        return 0.0
    return round(zero_result_count[0] / total, 4)


def get_total_searches() -> int:
    return total_count[0]
