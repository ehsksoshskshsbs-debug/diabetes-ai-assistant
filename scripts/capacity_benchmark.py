"""Build and query a 500k-row synthetic FTS index.

The corpus is deliberately non-medical and marked synthetic. It validates local
capacity mechanics without inflating the published medical knowledge count.
Production retrieval is expected to use OpenSearch from infra/docker-compose.yml.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import statistics
import time
from pathlib import Path


TOPICS = (
    "medication safety reviewed source",
    "diet meal planning reviewed source",
    "exercise activity reviewed source",
    "monitoring glucose reviewed source",
    "complication screening reviewed source",
    "followup visit record reviewed source",
)


def build_index(path: Path, count: int) -> float:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    started = time.perf_counter()
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=OFF")
        connection.execute("CREATE VIRTUAL TABLE knowledge_fts USING fts5(content, synthetic UNINDEXED)")
        batch: list[tuple[str, int]] = []
        for index in range(count):
            topic = TOPICS[index % len(TOPICS)]
            batch.append((f"{topic} capacity document {index}", 1))
            if len(batch) == 5_000:
                connection.executemany("INSERT INTO knowledge_fts(content, synthetic) VALUES (?, ?)", batch)
                batch.clear()
        if batch:
            connection.executemany("INSERT INTO knowledge_fts(content, synthetic) VALUES (?, ?)", batch)
        connection.commit()
    finally:
        connection.close()
    return time.perf_counter() - started


def benchmark(path: Path, query_count: int) -> list[float]:
    connection = sqlite3.connect(path)
    latencies: list[float] = []
    try:
        for _ in range(query_count):
            query = random.choice(("medication", "diet", "exercise", "monitoring", "complication", "followup"))
            started = time.perf_counter()
            connection.execute(
                "SELECT rowid, snippet(knowledge_fts, 0, '', '', '…', 8) FROM knowledge_fts WHERE knowledge_fts MATCH ? LIMIT 10",
                (query,),
            ).fetchall()
            latencies.append((time.perf_counter() - started) * 1000)
    finally:
        connection.close()
    return latencies


def percentile(values: list[float], ratio: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * ratio))]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=500_000)
    parser.add_argument("--queries", type=int, default=200)
    parser.add_argument("--db", type=Path, default=Path("data/capacity-test.db"))
    args = parser.parse_args()

    build_seconds = build_index(args.db, args.count)
    latencies = benchmark(args.db, args.queries)
    result = {
        "synthetic": True,
        "documents": args.count,
        "queries": args.queries,
        "build_seconds": round(build_seconds, 3),
        "p50_ms": round(statistics.median(latencies), 3),
        "p95_ms": round(percentile(latencies, 0.95), 3),
        "p99_ms": round(percentile(latencies, 0.99), 3),
        "target_p95_ms": 100,
        "passed": percentile(latencies, 0.95) <= 100,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
