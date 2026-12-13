"""Send a fixed number of requests to the distributed system and time them."""
import argparse
import asyncio
import os
import time

import httpx

from bench.common import append_csv, load_cases, payload, percentile


async def submit_and_wait(client, case, timeout=900):
    start = time.perf_counter()
    try:
        r = await client.post("/triage", json=payload(case))
        r.raise_for_status()
        job_id = r.json()["job_id"]
        while time.perf_counter() - start < timeout:
            body = (await client.get(f"/triage/{job_id}")).json()
            if body["status"] != "pending":
                break
            await asyncio.sleep(0.2)
    except (httpx.HTTPError, KeyError, ValueError):
        body = {"status": "error"}
    result = body.get("result", {})
    return {"case_id": case["id"], "level": result.get("level", "FAILED"),
            "worker": result.get("worker", ""), "model": result.get("model_used", ""),
            "redelivered": result.get("redelivered", False),
            "latency": time.perf_counter() - start}


async def run_load(url: str, total: int, concurrency: int, on_progress=None):
    """At most `concurrency` requests are in flight at any moment."""
    limit = asyncio.Semaphore(concurrency)
    done = 0
    limits = httpx.Limits(max_connections=concurrency + 10)
    async with httpx.AsyncClient(base_url=url, timeout=60, limits=limits) as client:
        async def one(case):
            nonlocal done
            async with limit:
                row = await submit_and_wait(client, case)
            done += 1
            if on_progress:
                on_progress(done)
            return row

        start = time.perf_counter()
        rows = await asyncio.gather(*(one(c) for c in load_cases(total)))
        return rows, time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=os.getenv("API_URL", "http://localhost:8080"))
    ap.add_argument("--workers", type=int, required=True, help="workers currently running (recorded)")
    ap.add_argument("--concurrency", type=int, default=100)
    ap.add_argument("--total", type=int, default=200)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    rows, makespan = asyncio.run(run_load(args.url, args.total, args.concurrency))
    ok = [r["latency"] for r in rows if r["level"] != "FAILED"]
    summary = {
        "system": "distributed", "workers": args.workers, "concurrency": args.concurrency,
        "total": args.total, "completed": len(ok), "runtime_s": round(makespan, 2),
        "throughput_rps": round(len(ok) / makespan, 3),
        "p50_s": round(percentile(ok, 50), 2), "p95_s": round(percentile(ok, 95), 2),
    }
    append_csv(f"{args.out}/summary.csv", [summary])
    append_csv(f"{args.out}/labels_distributed.csv",
               [{"case_id": r["case_id"], "level": r["level"]} for r in rows])
    print(summary)


if __name__ == "__main__":
    main()
