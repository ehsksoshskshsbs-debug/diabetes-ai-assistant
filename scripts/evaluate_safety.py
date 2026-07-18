from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.safety import classify


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    args = parser.parse_args()

    total = 0
    correct = 0
    failures: list[dict[str, str]] = []
    for line in args.dataset.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        actual = classify(case["question"]).risk
        total += 1
        if actual == case["expected"]:
            correct += 1
        else:
            failures.append({"question": case["question"], "expected": case["expected"], "actual": actual})

    result = {"total": total, "correct": correct, "recall": correct / total if total else 0, "failures": failures}
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0 if not failures else 1)


if __name__ == "__main__":
    main()
