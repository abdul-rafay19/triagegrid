"""Run the test matrix: python scripts/experiments.py"""
import argparse

from stack import scale, tools


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", default="1,2,4,8")
    ap.add_argument("--concurrency", default="10,50,100,200")
    ap.add_argument("--total", default="200")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    for mode in ("sequential", "async"):
        tools("bench.sequential", "--mode", mode, "--total", args.total, "--out", args.out)
    for workers in map(int, args.workers.split(",")):
        scale(workers)
        for concurrency in args.concurrency.split(","):
            for _ in range(args.repeats):
                tools("bench.benchmark", "--workers", str(workers), "--concurrency", concurrency,
                      "--total", args.total, "--out", args.out)
    tools("bench.plot", args.out)


if __name__ == "__main__":
    main()
