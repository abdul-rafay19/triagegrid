"""Turn results/summary.csv into speedup, efficiency, runtime and latency graphs."""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

out = sys.argv[1] if len(sys.argv) > 1 else "results"
df = pd.read_csv(f"{out}/summary.csv")
df = df[df.system == "distributed"]
# A run with failed requests did less work, so it must not count towards speedup.
bad = df.completed < df.total
if bad.any():
    print(f"WARNING: ignoring {bad.sum()} run(s) with failed requests")
df = df[~bad]
if df.empty:
    sys.exit("No complete runs to plot")
# Median over repeats.
m = df.groupby(["concurrency", "total", "workers"], as_index=False).median(numeric_only=True)

if 1 not in set(m.workers):
    sys.exit("Speedup needs a 1-worker run")
base = m[m.workers == 1].set_index(["concurrency", "total"]).runtime_s
m["speedup"] = [base.get((r.concurrency, r.total), float("nan")) / r.runtime_s for r in m.itertuples()]
m["efficiency"] = m.speedup / m.workers
m.round(3).to_csv(f"{out}/table.csv", index=False)

for column, label in [("runtime_s", "Runtime (s)"), ("speedup", "Speedup"), ("efficiency", "Efficiency"),
                      ("throughput_rps", "Throughput (requests/s)"), ("p50_s", "p50 latency (s)"),
                      ("p95_s", "p95 latency (s)")]:
    plt.figure(figsize=(6, 4))
    for concurrency, group in m.groupby("concurrency"):
        plt.plot(group.workers, group[column], marker="o", label=f"{concurrency} concurrent")
    if column == "speedup":
        ticks = sorted(m.workers.unique())
        plt.plot(ticks, ticks, "k--", label="ideal")
    plt.xlabel("Workers")
    plt.ylabel(label)
    plt.xticks(sorted(m.workers.unique()))
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"{out}/{column}.png", dpi=160)
    plt.close()
print(m.round(3).to_string(index=False))
