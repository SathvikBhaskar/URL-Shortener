# URL Shortener

A backend performance project built with **FastAPI, PostgreSQL, Redis, and Kafka**.
It separates the work needed to redirect a user from the work needed to count
that click.

| Engineering decision | Why it matters |
| --- | --- |
| [Cache redirects in Redis](app/main.py) | A warm redirect reads Redis and returns a 302 without querying PostgreSQL. |
| [Queue click analytics](app/analytics.py) | A bounded in-process queue lets redirects return without waiting for Kafka; events can be lost under pressure. |
| [Generate Base62 Snowflake IDs](app/id_generator.py) | IDs are generated without a database sequence. Each process needs its own machine ID. |

**Reported benchmark:** The earlier k6 write-up reports **875 requests/sec at 177 ms p95**
at 100 virtual users, with one API process and a warm cache. This is a redirect-only
result, not a link-creation benchmark or a production capacity claim.
See [benchmark context and verification](docs/benchmark.md).

## Architecture

```text
                    client
                      │
                      ▼
                ┌───────────┐
                │   nginx   │  static frontend + reverse proxy
                └─────┬─────┘
                      │
              ┌───────▼────────┐        hit ──────────────► 302 (no DB query / Kafka wait)
              │    FastAPI     │
              └───┬────────┬───┘
        miss      │        │  enqueue (never blocks)
          ┌───────▼──┐  ┌──▼──────────────┐
          │  Redis   │  │ asyncio.Queue   │
          └───────┬──┘  └──┬──────────────┘
                  │        │ drain loop, 100 ms batches
          ┌───────▼──┐  ┌──▼──────────────┐
          │ Postgres │◄─│ Kafka consumer  │  aggregates clicks per code
          └──────────┘  └─────────────────┘  commits offsets + counts atomically
```

## Design decisions

- **Snowflake IDs, not hashes.** 41-bit timestamp + 10-bit machine ID + 12-bit sequence
  allows up to 4,096 sequence values per node per millisecond, a format limit rather
  than measured throughput. Unique `INSTANCE_ID` values keep replicas apart; the
  generator rejects a backwards clock.
- **Base62 of the ID.** Dense, URL-safe, and reversible. The numeric ID embeds a timestamp;
  that does not guarantee global insertion order across workers.
- **A pool that waits instead of failing immediately.** The Redis client uses an
  explicitly sized blocking pool with a finite wait. The goal is to avoid sending
  a burst of otherwise cacheable requests to PostgreSQL when Redis connections
  briefly fill up.
- **Cache-first redirects.** A hit is one Redis `GET` and a `302`; the row is only read
  from PostgreSQL on a miss, then cached for an hour.
- **Keep broker waits off the redirect path.** Click events go into a bounded
  `asyncio.Queue` (`put_nowait`, no await) and a background loop drains them to Kafka in
  batches after a 100 ms sleep. If the queue is full, events are dropped — a dropped click is
  cheaper than a slow redirect.
- **Kafka consumer checkpoints.** The worker batches counts per partition and records
  the last processed offset in the same database transaction as the counts. It skips
  an entirely replayed batch; a batch that overlaps a saved offset is not fully
  deduplicated yet. Click counts are best-effort.

## Quick start

Requires Docker and Docker Compose. This is a local development stack with demo credentials; do not expose it to the public Internet.

```bash
docker compose up --build
```

Then open <http://localhost> for the web form, or use the API directly:

```bash
# Create a short link
curl -fsS -X POST http://localhost/api/shorten \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com/"}'

# Inspect the redirect without following it. Use the returned short_code.
curl -i "http://localhost/<short_code>"

# Liveness
curl -fsS http://localhost/health
```

The default Compose configuration starts one API process. nginx supports an upstream
with more than one replica, but the checked-in Compose file assigns a fixed host
port and a single Snowflake machine ID. Before testing replicas, configure distinct
machine IDs and remove or change the conflicting host-port mapping.

## API

| Method | Path | Body / Params | Response |
| --- | --- | --- | --- |
| `POST` | `/api/shorten` | `{"url": "https://..."}` | `200` `{"short_code", "short_url"}` |
| `GET` | `/{short_code}` | 1–12 alphanumeric chars | `302` to the target, `400` malformed, `404` unknown |
| `GET` | `/health` | — | `200` `{"status": "ok"}` |

## Configuration

All settings come from environment variables (see `app/config.py`); the Compose file
supplies development defaults.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql://admin:admin@postgres:5432/url_db` | PostgreSQL DSN (asyncpg is derived from it) |
| `REDIS_HOST` / `REDIS_PORT` | `redis` / `6379` | Redirect cache |
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:9092` | Analytics broker |
| `KAFKA_TOPIC_ANALYTICS` | `url_clicks` | Click event topic |
| `BASE_URL` | `http://localhost:8000` | Prefix used in the returned `short_url` |
| `INSTANCE_ID` | `1` | Snowflake machine ID (0–1023), must differ per replica |

The credentials in `docker-compose.yml` are for local development only.

## Project layout

```text
app/
  main.py            FastAPI app: /health, /api/shorten, /{short_code}
  id_generator.py    Snowflake ID generator (thread-safe, clock-regression guard)
  base62.py          ID → short code
  cache.py           async Redis client
  db.py              async engine for the API, sync engine for the worker
  models.py          URLs and consumer_offsets tables
  analytics.py       bounded queue + 100 ms Kafka drain loop
  worker.py          Kafka consumer: aggregate clicks, idempotent offset commit
frontend/index.html  single-page form
nginx.conf           static files + proxy to the API
init.sql             schema and indexes (also created by SQLAlchemy on startup)
k6/                  load tests (via nginx, and direct to the API)
tests/               unit and integration scripts
```

## Tests

Unit tests need no services:

```bash
python tests/test_logic.py               # 100k IDs: uniqueness + ordering
python tests/test_snowflake_overflow.py  # sequence rollover under load
```

Integration scripts expect the Compose stack and the Python `requests` package.
They were not rerun in the latest verification pass. The cache behavior script
restarts Redis, so run it only against a disposable local stack.

```bash
python tests/smoke_test.py            # shorten + follow a redirect
python tests/test_redirection.py      # cache miss → 302 → row present
python tests/test_cache_behavior.py   # cold vs warm cache (restarts Redis)
python tests/test_concurrent.py       # 100 concurrent writes
python tests/spike_test.py            # burst of concurrent writes
python tests/stress_master.py         # input validation and edge cases
```

To repeat the reported single-replica measurements, use the
[benchmark procedure](docs/benchmark.md).

## Known limitations

- PostgreSQL, Redis, and Kafka are single-node in Compose. No verified
  multi-replica throughput result is presented here.
- Click counts can be lost when the queue is full or Kafka is unavailable;
  partial replays can overcount.
- No user ownership, custom aliases, or expiry yet. Public use would require
  abuse controls, production authentication, and hardened service settings.
- Runtime dependencies are not locked. The PostgreSQL driver is selected
  explicitly in [database configuration](app/db.py), but future package
  releases can still change clean-build behavior.

## License

MIT — see [LICENSE](LICENSE).
