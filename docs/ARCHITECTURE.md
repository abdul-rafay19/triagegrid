# Architecture

```mermaid
flowchart LR
  C[Client] --> N[Nginx]
  N --> A[FastAPI x3]
  A -->|queue job| R[(Redis)]
  R -->|take job| W[Celery workers x N]
  W -->|store result| R
  W --> L[LLM API or mock]
  F[Flower] --- R
```

## Parallelism
Task-level: each request is an independent job. Workers never talk to each other.
The work is mostly waiting for the model (I/O-bound).

## Reliability
| Failure | Handling |
|---|---|
| Worker container dies | job is restored after the visibility timeout (90 s) |
| Pool process dies | `reject_on_worker_lost` re-queues it |
| Job delivered twice | a stored success is returned, not recomputed |
| Model slow, gone or rate limited | next model in the chain |
| All models fail | 2 retries with backoff, then `failed` |
| API container dies | Nginx tries another; Docker restarts crashed containers |

## Container decisions
Multi-stage image, non-root user, read-only filesystem, all capabilities dropped,
CPU and memory limits, health checks, log rotation, Redis not published, and
published ports bound to localhost only.

## Known limits
Single Redis and single Nginx, one host, no authentication or TLS, and symptom
text is kept in Redis (also on its volume) for up to an hour. Local use with
synthetic data only.
