# Benchmark and verification

## Previously reported results

These figures are from the repository's earlier benchmark write-up, not
new measurements from this review. The recorded setup was one Uvicorn API
process, requests through nginx, Redis warm, and a 12-core Docker Desktop host
running the stack and k6 on the same machine. Runs lasted 30 seconds, with
three runs per load level and the median run data reported.

| Concurrent virtual users | Requests/s | p50 | p95 |
| --- | ---: | ---: | ---: |
| 50 | 882 | 50 ms | 113 ms |
| 100 | 875 | 100 ms | 177 ms |

This workload repeatedly requests an existing short code. It does not
measure cold-cache reads, link creation, end-to-end click-count delivery,
or replica scaling. Raw k6 exports are not present on `main`; no new
numbers or error rates are claimed here.

## Repeat on a disposable local stack

1. Start the single-replica Compose stack with `docker compose up -d --build`.
2. Create a short link via the [README example](../README.md#quick-start).
   Set `CODE` to the returned `short_code`; calling the GET URL once warms Redis.
   Confirm it returns 302 without following the redirect.
3. Use the existing [nginx benchmark](../k6/load_test.js). Run each level
   three times and retain the per-run JSON summaries, including errors.

```sh
CODE='<returned-short-code>'
k6 run --vus 50 --duration 30s -e BASE_URL=http://localhost -e CODE="$CODE" --summary-export=run-50-01.json k6/load_test.js
k6 run --vus 100 --duration 30s -e BASE_URL=http://localhost -e CODE="$CODE" --summary-export=run-100-01.json k6/load_test.js
```

Change the output file name on repeats. Record the commit, machine, date,
container versions, and HTTP error rates alongside throughput and latency.
The [direct API script](../k6/direct_test.js) bypasses nginx and defaults to
port 8000; label that run separately.

## Latest verification

On 2026-12-04, using Python 3.12.16 and application code at
[`1cab043`](https://github.com/SathvikBhaskar/URL-Shortener/commit/1cab04342b7b7377f23ac48173b7f28ddb927082):

- `python tests/test_logic.py` passed: 100,000 unique IDs, ordering and encoding checks.
- `python tests/test_snowflake_overflow.py` passed: 5,000 generated IDs, no duplicates.
  The script checks uniqueness across the run; it does not force the
  sequence rollover deterministically.
- `python -m compileall -q app tests` passed.
- Docker and k6 were not available in the review environment. The live
  Compose integration and historical load-test figures were not rerun.
