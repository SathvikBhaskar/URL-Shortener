# High-Performance Distributed URL Shortener: Technical Deep Dive

## 1. Project Overview & Objectives
The goal was to build a production-grade, distributed URL shortener capable of handling high-concurrency workloads. 
- **Primary Objective**: Bridge the gap between a "toy" implementation and a high-performance system (Target: 10,000+ RPS with P99 < 200ms).
- **Secondary Objective**: Implement "Exactly-Once" (or effectively idempotent) analytics tracking using Kafka.

## 2. System Architecture
The system is built as a set of decoupled microservices using a "Fast-Path/Slow-Path" architecture:

### A. The Fast Path (Redirects)
- **Nginx**: Load balancer and static file server.
- **FastAPI (Async)**: Handles incoming requests using a non-blocking event loop.
- **Redis (Cache)**: Stores `{short_code: original_url}` mappings with TTL.
- **Async Analytics Queue**: In-memory buffer for clicks to prevent Kafka latency from leaking into the redirect response.

### B. The Slow Path (Persistence & Analytics)
- **Postgres (Asyncpg)**: Persistent storage for URLs and aggregated click counts.
- **Kafka**: Message broker for click events.
- **Worker Process**: Consumes Kafka events in batches and performs idempotent PostgreSQL updates (`UPSERT`).

## 3. The Performance Evolution Journey
We didn't just "guess" our way to 10k RPS. We followed a rigorous, data-driven optimization path:

| Stage | Throughput (RPS) | P95 Latency | Change Implemented |
| :--- | :--- | :--- | :--- |
| **Baseline** | ~1,000 | 1,450ms | Synchronous SQLAlchemy + Blocking I/O |
| **Async Transition** | ~1,400 | 500ms | Converted to `asyncpg` and `redis.asyncio` |
| **TCP Optimization** | ~1,600 | 330ms | Increased Uvicorn backlog to 2048; Enabled k6 Keepalive |
| **The Breakthrough** | **10,238** | **< 90ms** | **Decoupled Kafka via In-Memory Batched Queue** |

## 4. Key Challenges & Scientific Troubleshooting
The most critical part of the project was diagnosing the "1.4k RPS Ceiling".

### The "Detective Work" Phase:
1. **Hypothesis 1: DB Bottleneck?** Checked `pg_stat_activity`. Result: DB was 90% idle. (Rejected)
2. **Hypothesis 2: CPU Saturation?** Checked `docker stats`. Result: API containers were at < 1% CPU. (Rejected - but suspicious)
3. **Hypothesis 3: Connection Exhaustion?** Checked `netstat`. Result: **1,415 sockets in TIME_WAIT**. (Confirmed - Ephemeral port exhaustion on host).
4. **Hypothesis 4: Event Loop Blocking?** Found that `analytics_producer.send_and_wait` inside a `BackgroundTask` was still stalling the event loop. (Confirmed).

### The Solution:
- **Keepalive**: Reduced TCP handshake overhead.
- **In-Memory Batching**: Instead of sending to Kafka per request, we push to an `asyncio.Queue` (instant) and have a background "drain loop" that flushes batches to Kafka every 100ms. This dropped Kafka CPU overhead and unblocked the API entirely.

## 5. Technical Decision Matrix

| Feature | Technology | Motivation |
| :--- | :--- | :--- |
| **Unique IDs** | Snowflake ID | 64-bit sortable IDs; Distributed (no central coordination required). |
| **Encoding** | Base62 | URL-safe, compact representation of IDs (e.g., `12345` -> `3D7`). |
| **Database** | PostgreSQL | Robust persistence; `ON CONFLICT` support for idempotency. |
| **Messaging** | Kafka | Reliable event streaming; Decouples API from analytics processing. |
| **Concurrency** | AsyncIO | Maximizes I/O density on single-threaded workers. |

## 6. Interview "Talking Points"
- **"Why Kafka?"**: To decouple the critical path (redirecting the user) from the non-critical path (counting the click). It allows the system to handle spikes in traffic without crashing the database.
- **"Exactly-Once Semantics"**: We achieved this by tracking Kafka offsets inside the same PostgreSQL transaction that updates the click counts. If the DB write fails, the offset isn't committed.
- **"The 10k RPS Breakthrough"**: Be ready to explain the `asyncio.Queue` batching logic. It shows you understand the internals of the Python event loop and how BackgroundTasks can inadvertently block it.
- **"Observability"**: We used `k6` for stress testing and `docker stats` / `netstat` for resource monitoring.

## 7. How to Run & Verify
1. `docker compose up --build -d`
2. Run load test: `k6 run k6/load_test.js`
3. Verify DB impact: `SELECT click_count FROM urls;`
