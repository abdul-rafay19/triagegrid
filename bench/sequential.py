"""Baselines that use no queue and no workers.

  --mode sequential  one request at a time (the baseline in the proposal)
  --mode async       asyncio in one process (how the original FastAPI app behaves)
"""
import argparse
import asyncio
import time

from bench.common import append_csv, load_cases, payload, percentile
from triagegrid.pipeline import Pipeline


async def run(mode: str, total: int, concurrency: int):
    pipeline = Pipeline()
    await pipeline.run(symptoms="warm up request")  # load index and open connection
    limit = asyncio.Semaphore(1 if mode == "sequential" else concurrency)
    start = time.perf_counter()

    async def one(case):
        async with limit:
            try:
                level = (await pipeline.run(**payload(case)))["level"]
            except Exception:
                level = "FAILED"
        # Every request "arrives" at time zero, so latency includes waiting.
        return {"case_id": case["id"], "level": level, "latency": time.perf_counter() - start}

    rows = await asyncio.gather(*(one(c) for c in load_cases(total)))
    return rows, time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["sequential", "async"], default="sequential")
    ap.add_argument("--total", type=int, default=100)
    ap.add_argument("--concurrency", type=int, default=100)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    rows, makespan = asyncio.run(run(args.mode, args.total, args.concurrency))
    ok = [r["latency"] for r in rows if r["level"] != "FAILED"]
    summary = {
        "system": args.mode, "workers": 1,
        "concurrency": 1 if args.mode == "sequential" else args.concurrency,
        "total": args.total, "completed": len(ok), "runtime_s": round(makespan, 2),
        "throughput_rps": round(len(ok) / makespan, 3),
        "p50_s": round(percentile(ok, 50), 2), "p95_s": round(percentile(ok, 95), 2),
    }
    append_csv(f"{args.out}/summary.csv", [summary])
    append_csv(f"{args.out}/labels_{args.mode}.csv",
               [{"case_id": r["case_id"], "level": r["level"]} for r in rows])
    print(summary)


if __name__ == "__main__":
    main()
