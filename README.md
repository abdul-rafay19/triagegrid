# TriageGrid: Distributed Medical Triage Service (MediMind Scale-Up)

A distributed, fault-tolerant service for preliminary symptom triage, built for a
Parallel and Distributed Computing course. It is **not** a diagnosis tool. Use
synthetic text only.

The triage idea, knowledge base and fallback approach come from our team leader's
earlier project, [MediMind](https://github.com/abdul-rafay19/MediMind).

Stack: Nginx, FastAPI, Celery, Redis, Docker Compose.
Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start
Needs Docker Desktop (Compose v2). No API key needed: a mock LLM is included.

```bash
docker compose --profile tools build
docker compose up -d --wait
python scripts/smoke_and_faults.py
```

| URL | What |
|---|---|
| http://localhost:8080/docs | API |
| http://localhost:5555 | Flower (worker monitoring) |

```bash
docker compose up -d --scale worker=8   # change worker count
docker compose logs -f worker
docker compose down                      # add -v to delete queued data
```

## Experiments
```bash
python scripts/experiments.py            # baselines, 1/2/4/8 workers, graphs in results/
```
The full matrix takes about 3 hours. Results append to `results/summary.csv`,
so empty `results/` before a fresh set.

Two baselines are measured: `sequential` (one at a time) and `async` (one process
with asyncio). For this I/O-bound work `async` can beat several workers. Report
both: the queue buys crash recovery and room to add machines.

The mock only waits and matches keywords, so its labels say nothing about accuracy.

## Real model runs
Copy `.env.example` to `.env`, fill it in, then:
```bash
docker compose --profile tools run --rm tools python -m bench.check_models
docker compose up -d --wait
docker compose --profile tools run --rm tools python -m bench.benchmark --workers 4 --total 30 --concurrency 10 --out results/real
```
Free API tiers are rate limited, so keep these runs small.

## Tests
```bash
pip install -r requirements-dev.txt
pytest
```
CI runs the unit tests, then builds the Docker stack and runs the fault checks.

## Layout
```
src/triagegrid/  API, worker task, pipeline, mock LLM
bench/           baselines, load test, graphs, synthetic cases
scripts/         experiment and fault-test runners
deploy/          Nginx config
```
