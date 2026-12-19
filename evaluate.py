"""Synthetic regression cases, not an estimate of real-world accuracy."""

from collections import Counter
import json
from pathlib import Path
from detector import handler


def run(check=handler):
    errors = []
    counts = Counter()
    cases = json.loads(Path("scenarios.json").read_text(encoding="utf-8"))
    for index, (group, expected, *messages) in enumerate(cases, 1):
        event = (
            {"messages": messages} if group == "linked" else {"message": messages[0]}
        )
        result = check(event, None)
        predicted = "high" if result["level"] == "High risk" else "caution"
        counts[expected, predicted] += 1
        if predicted != expected:
            errors.append((index, expected, result["level"]))
    return counts, errors


if __name__ == "__main__":
    counts, errors = run()
    print(counts)
    for err in errors:
        print(*err)
    raise SystemExit(bool(errors))
