## Polyglot AI-Ops Orchestrator

[![stack](https://img.shields.io/badge/Stack-Django%20%7C%20FastAPI%20%7C%20Flask%20%7C%20Celery-blue)](#)
[![queue](https://img.shields.io/badge/Async-Redis%20%2B%20Celery-orange)](#)
[![data](https://img.shields.io/badge/DB-Postgres%20%2B%20pgvector-success)](#)
[![obs](https://img.shields.io/badge/Observability-Prometheus%20%7C%20Grafana%20%7C%20Phoenix-critical)](#)

Multi-service demo showing an async AI-ops control plane: Django for auth/admin, FastAPI as the gateway/producer, Flask as the CrewAI/LangGraph worker with Celery, plus Redis, Postgres (pgvector), Prometheus/Grafana, and Arize Phoenix tracing.

### Service map
| Service | Purpose | Port |
| --- | --- | --- |
| Django brain | Auth, admin, data authority | 8000 |
| FastAPI gateway | JWT validation, task enqueue, WebSocket streaming (Redis Pub/Sub) | 8001 |
| Flask worker (Celery) | CrewAI/LangGraph agents, task consumption | 9100 (metrics) |
| Redis | Broker + Pub/Sub | 6379 |
| Postgres (pgvector) | System of record + embeddings | 5432 |
| Prometheus | Metrics scrape | 9090 |
| Grafana | Dashboards | 3000 |
| Phoenix (Arize) | Tracing UI | 6006 |

### Quick start
1) Copy env: `cp .env.example .env` and set secrets/keys.
2) Launch stack: `make up` (or `docker compose up -d --build`).
3) Follow logs: `make logs`.

### Smoke test (once running)
- Health: `curl http://localhost:8001/health` (gateway) and `curl http://localhost:8000/metrics` (Django metrics).
- Queue a task (needs JWT): `POST http://localhost:8001/tasks` with `AgentTaskRequest` JSON; expect `{"queued": true, "job_id": ...}`.
- Stream results: connect WebSocket to `ws://localhost:8001/ws/agents/{job_id}` and watch Redis-published chunks.

### How it flows
- FastAPI validates JWT, enqueues Celery task to Redis queue `agent_runs`.
- Flask/Celery consumes the task, runs the agent, and publishes progress to Redis channel prefix `agent_result:{job_id}`.
- FastAPI WebSocket streams those messages to the client.
- Django stores system state and can be extended with models for users/agents/jobs.

### Observability
- Prometheus scrapes Django (8000), FastAPI (8001), worker metrics (9100).
- Grafana (3000, admin/admin by default) reads Prometheus; import dashboards from `infra/prometheus` if you add more.
- Phoenix (6006) hosts Arize tracing; wire worker spans via the Phoenix client in [services/worker_flask/worker/tasks.py](services/worker_flask/worker/tasks.py).

### Dev loop tips
- Rebuild a single service: `docker compose build worker_flask && docker compose up -d worker_flask`.
- Restart after code change without rebuild (mounted volumes): `docker compose restart gateway_fastapi`.
- Inspect containers: `docker compose ps`.

### Next steps
- Django: add models (User/AgentConfiguration/Job/VectorStoreIndex), JWT issuance endpoints, and migrations.
- Worker: replace the stub loop with real CrewAI/LangGraph chain and Phoenix tracing hooks.
- Gateway: tighten auth for WebSockets and add request validation/error handling.
- Metrics: ensure the worker metrics server runs alongside Celery (sidecar or process manager).
