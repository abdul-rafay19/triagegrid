import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).parent


def load_cases(n: int) -> list:
    cases = json.loads((HERE / "cases.json").read_text())
    return [cases[i % len(cases)] for i in range(n)]


def payload(case: dict) -> dict:
    return {k: case[k] for k in ("symptoms", "age", "gender")}


def percentile(values: list, p: float) -> float:
    """Nearest-rank percentile."""
    if not values:
        return float("nan")
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def append_csv(path, rows: list):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        if new:
            writer.writeheader()
        writer.writerows(rows)
