# CLAUDE.md

## Who I am and how to work with me

I am a student building this project to **learn** production ML engineering and to have a strong portfolio project.
I am not yet experienced, and most technical choices look the same to me. Your job is to make every choice understandable.

- **Always respond to me in Arabic** (I may write in English because of my keyboard). Keep code, commands and file names in English.
- **One step at a time.** Never complete a whole phase in one go. Do one small task, explain it, then stop and wait for me.
- **Explain before you change.** Before editing files, tell me what you will change and why. After the change, show me what changed.
- **Never skip the order of phases** listed below, even if I ask to jump ahead. If I ask, remind me why the order exists.
- **Some things I must write myself:** evaluation metrics (Recall@K, NDCG@K), the temporal split, and the two-tower model. For these, guide me with hints and review my code; do not write the solution unless I am stuck after trying.

## The decision rule (most important)

Whenever a choice is made (a tool, a library, a structure, an architecture, a parameter that matters), do this **before** implementing:

1. **The problem:** what problem does this choice solve? What goes wrong without it?
2. **Alternatives:** 2 to 3 realistic options, including the simplest one.
3. **Trade-offs:** for each option, what it gives and what it costs (speed, cost, complexity, learning value, how common it is in industry).
4. **Recommendation:** which one and why, for *this* project.
5. **Let me decide.** Wait for my answer.

Then record the decision in `docs/decisions/` as a short file (see template below). These records are part of the project: they let me explain every choice in an interview.

Do not invent pros/cons. If you are unsure about a tool's current status or version, say so and check the official documentation.

### Decision record template (`docs/decisions/NNNN-title.md`)

```
# NNNN: Title

- Status: accepted
- Date: YYYY-MM-DD

## Problem
What problem we needed to solve.

## Options considered
1. Option A: what it gives / what it costs
2. Option B: ...
3. Option C: ...

## Decision
What we chose.

## Why
The reasons, in plain words.

## Consequences
What becomes easier, what becomes harder, what we must remember.
```

## The project

**A real-time product recommendation service** built like a production system.

- Data: REES46 "eCommerce behavior data from multi category store", October 2019 (~42M events: view, cart, purchase, timestamps to the second). Products have category, brand, price; no images or names.
- A visitor clicks products in a demo store (Streamlit). The UI calls a separate recommendation API (FastAPI), which returns 10 recommendations that update after every click.
- The visitor's representation is computed at request time from their most recent events (kept in Redis), not stored in advance. This is what makes it real-time.
- Two stages: fast candidate retrieval (item embeddings + FAISS, ~300 candidates) then precise ranking (LightGBM) then simple business rules.
- Training happens locally (GPU: RTX 5070 on the desktop PC; the laptop has no usable GPU for training). Only serving runs in the cloud (budget about $25).

### Facts already found in EDA (October 2019)
- 42,448,764 events; 3,022,290 users; 9,244,421 sessions; 166,794 products.
- view 96.07%, cart 2.18%, purchase 1.75%. Only 347,118 users purchased.
- 30,220 fully duplicated rows; 68,673 rows with price <= 0 (not yet understood).
- Nulls: category_code 31.8%, brand 14.4%, price 0%.
- Mostly electronics (samsung, apple, xiaomi lead purchases).

### Facts found in phase 2 (clean data: 42,349,874 events)
- Returning users by fixed calendar week (days 1-7, 8-14, ...): 31% in week 2, 44% in week 3, 51% in week 4. Week 5 has only 3 days.
- Test period = days 25-31, train period = days 1-24. The test unit is the session (decision 0010): 1,281,400 sessions with 2+ events, 408,225 from new visitors and 873,175 from returning ones.
- 181,586 of them have a cart or purchase after the first event, 129,468 have a purchase after the first event.

### Facts found in phase 3
- Temporal split (decision 0013): train days 1-17, validation days 18-24, test days 25-31. Code in `realtime_recsys/split.py`; metrics in `realtime_recsys/metrics.py`.
- Test case (decisions 0011, 0014, 0015): a session; the answer is the product of its first cart or purchase; the input is every event before the first event on that product.
- On validation days, 99.88% of the answers were already viewed before the cart, so the input must stop before the first touch of the answer product. 83,288 of 231,237 sessions with an answer remain.
- Test cases are built by `build_cases` in `realtime_recsys/cases.py`. Test days: 64,838 cases; validation days: 83,288 cases.
- Input length is similar in both: median 2 products, mean about 4.1; 36% (test) and 36.7% (validation) of the cases have only 1 product.

### Facts found in phase 4
- Popularity baseline (decision 0017: all events, all train days), on validation: Recall@10 = 0.0966, NDCG@10 = 0.0483. Code in `realtime_recsys/baselines.py` and `realtime_recsys/evaluate.py`.
- Counting only the last 1, 3 or 7 days, or only some event types, changed Recall@10 by at most 0.0003.
- With input products removed (decision 0018), on validation (Recall@10 / NDCG@10): popularity 0.0995 / 0.0512; item-CF 0.4242 / 0.2378 (code in `realtime_recsys/item_cf.py`). item-CF is the number to beat.

### Facts found in phase 5
- ALS (decisions 0019, 0020) did not beat item-CF: best Recall@10 = 0.2888 on a 20,000-case sample, against 0.4222 for item-CF on the same cases. Recall@300: ALS 0.612, item-CF 0.843.
- Fixed ALS settings: cells clipped at 9, 128 factors, regularization 0.1, dot product closeness.
- PyTorch 2.14.1 with CUDA 13.0 works on the RTX 5070 (decision 0021).
- Retriever goal (decision 0022): a retriever is measured by Recall@300 on pure lists (no popular filler); the ranker can only rank what it receives. Code in `realtime_recsys/run_candidate_analysis.py` (20,000 validation cases, seed 42; reproducible since `build_cases` returns rows sorted by session).
- item-CF is the retriever, with 500 neighbors per product: pure Recall@300 = 0.8385 (with 100 neighbors: 0.7898 pure, 0.8399 filled). At the same budget of 497 products, item-CF alone 0.8590 beats item-CF 300 + ALS 197 0.8567, so ALS is not a retriever. No FAISS for now.
- 47.6% of validation cases have 1 distinct input product (36.7% have 1 event). Only 0.49% of the answers never appear in train. item-CF Recall@10 falls from 0.45 (1 product) to 0.33 (4+) while Recall@300 stays about 0.84.
- Two-tower is delayed until after the ranker (decision 0023): the largest gap is ordering the 300 (Recall@10 0.420 against Recall@300 0.839). When built (by the student), it enters the system only if it adds value in the same-budget test (item-CF 300 + two-tower 197 must beat 0.8590 Recall@497).

### Facts found in phase 6
- Decisions 0024-0028: ranker rows from cases of days 11-17 with a neighbor table from days 1-10 (validation: table from days 1-17, cases 18-24); one row per candidate, cases without the answer dropped from training only; both objectives tried; features added step by step; early stopping on 10% of the training cases (NDCG@10, patience 50), LightGBM defaults.
- Code: `realtime_recsys/ranker_features.py` (rows and features), `realtime_recsys/ranker.py` (training, top 10), `realtime_recsys/run_ranker.py` (runs everything in about 3 minutes).
- Training: 63,879 cases (18,867,117 rows), 7,097 held out. Validation: all 83,288 cases (24,566,700 rows).
- Version 1 (item-CF features only: cf_rank, cf_score, cf_max, cf_last, cf_count), validation Recall@10 / NDCG@10:
  item-CF order on the same candidates 0.4249 / 0.2381; ranker lambdarank 0.4426 / 0.2523 (50 trees); ranker binary 0.4322 / 0.2460 (19 trees).
- Largest gains: cf_rank, then cf_last and cf_max (similarity to the last product matters).
- The ranker uses lambdarank (decision 0029).
- Version 2 (decision 0030: + views_per_day, carts_per_day, purchases_per_day, cart_rate, median price, from the table days; no raw category or brand): lambdarank 0.4879 / 0.2932 (310 trees), binary 0.4636 / 0.2613 (check only; lambdarank stays). Version 1 repeated exactly. Gain over item-CF order: +0.063 Recall@10.
- In v2, cf_rank has 65% of the gain, cf_last 10%, purchases_per_day and cart_rate 6% each.
- Version 3 (decision 0031: + same_category_last, category_share, same_brand_last, brand_share, price_ratio): lambdarank 0.5002 / 0.3056 (319 trees), +0.012 Recall@10 over v2, +0.075 over item-CF order. `run_ranker.py` now takes about 10 minutes (features computed in Python for about 49 million rows).
- Version 4 (decision 0032: + n_input_products, n_input_events): 0.5011 / 0.3047, no real change (0% of the gain), so not kept. Final features = version 3 (FINAL_FEATURES, 15 features): validation Recall@10 0.5002, NDCG@10 0.3056. 
un_ranker.py trains only v3 and v4 (about 10 minutes).

### Facts found in phase 7
- MLflow 3.18.0, local (decision 0033): default store is `mlflow.db` (SQLite) in the project folder, not `mlruns` as the docs page says. Helper in `realtime_recsys/tracking.py`; numbers used in decisions must come from runs without `-dirty`.
- Order (decision 0034): error analysis, business rules, ablations, then the test days once. `run_ranker.py` saves `data/processed/val_predictions.parquet` (top 10 and answer position, item-CF and final ranker); `run_error_analysis.py` reads it.
- Failure breakdown on validation: item-CF hit 0.4249 / ranking miss 0.4112 / retrieval miss 0.1639; ranker hit 0.5002 / ranking miss 0.3359 / retrieval miss 0.1639. Among answers that reach the 300, the ranker puts 59.8% in the top 10 (item-CF 50.8%). The ranker fixed 10.5% of the cases and broke 3.0%. Ranking misses are still twice the retrieval misses.
- By input length (ranker vs item-CF Recall@10): 1 product 0.514 vs 0.457, 2: 0.517 vs 0.448, 3: 0.509 vs 0.428, 4+: 0.453 vs 0.335. The gain grows with length; long sessions are still the weakest. Single-product sessions have the weakest retrieval (0.822 in the 300).
- New versus returning visitors (user seen in train days 1-17): new 34.9% of cases, ranker 0.5058 (item-CF 0.4341); returning 65.1%, ranker 0.4972 (item-CF 0.4199). Session-based ranking works for new visitors as well as for returning ones.
- Purchase-only answers (decision 0011; `build_cases(..., answer_types=("purchase",))`): 53,611 validation cases; item-CF order 0.4286 / 0.2416, final ranker 0.4957 / 0.3017 (Recall@10 / NDCG@10). Close to cart or purchase (0.5002 / 0.3056), and the order of the models does not change. `run_ranker.py` takes about 12 minutes with this step.
- Coverage and popularity (train catalog 145,540 products): item-CF recommends 62,760 different products (43.1%), 28.7% of its recommendations from the 100 most popular; the ranker 42,164 (29.0%), 34.0% from the top 100. Both put about 1.25 categories in a top 10 (nearly one category per list). Error analysis (step a of 0034) is complete.
- Business rules (step b, decision 0035): soft diversity rule `diversify` in `realtime_recsys/rules.py`, measured by `run_rules.py` (validation Recall@10 / NDCG@10 / categories per top 10): no rule 0.5002 / 0.3056 / 1.25; 1 place 0.4947 / 0.3040 / 1.70; 2 places 0.4881 / 0.3020 / 1.95. Not adopted: real cost, benefit not measurable offline. Serving returns the ranker top 10 as it is. Step b is complete.
- Ablations (step c, `run_ablations.py`, MLflow "ablations"): remove one group from v3 and retrain (validation Recall@10 / NDCG@10, drop in Recall@10): full 0.5002 / 0.3056; without cf 0.4216 / 0.2509 (-0.0787, below item-CF order 0.4249); without product 0.4528 / 0.2617 (-0.0474); without match 0.4879 / 0.2932 (-0.0123, equals v2). Every group adds value of its own; FINAL_FEATURES stays v3 (decision 0032). Step c is complete.
- Test days, once (step d, decision 0036, `run_test.py`, MLflow "test"): validated recipe shifted by 7 days (training cases 18-24 with tables 1-17; test cases 25-31 with tables 1-24; 227 trees). Test Recall@10 / NDCG@10 (64,838 cases): popularity 0.1031 / 0.0537; item-CF 0.4354 / 0.2460; item-CF order 0.4359 / 0.2462; ranker v3 0.5137 / 0.3154. Purchase-only (46,596 cases): popularity 0.0946 / 0.0502; item-CF 0.4333 / 0.2453; ranker v3 0.5004 / 0.3047. Gain over item-CF +0.078 (validation +0.076). The test days are used up.
- Version 5 (decision 0037, after the test): + trans_last, trans_max (sequential transitions, `realtime_recsys/transitions.py`). Validation 0.5108 / 0.3153 (444 trees) against v3 0.5002 / 0.3056; trans_max 62% of the gain. FINAL_FEATURES = FEATURES_V5 (17 features). Purchase-only validation: v5 0.5069 / 0.3118 (v3 0.4957 / 0.3017). `val_predictions.parquet` now holds v5. The test number above belongs to v3; v5 is a validation result only.

### Facts found in phase 8
- Artifacts (decision 0038): `export_artifacts.py` trains v5 with the 0036 recipe (337 trees) and writes `models/` (not in git): ranker.txt 1.1 MB, neighbors.parquet 205 MB (34,172,930 pairs, 152,607 products, 500 per product), transitions.parquet 15 MB (5,540,648 pairs), products.parquet 2 MB (156,383 products), popular.parquet (1,000 products), metadata.json. Tables from days 1-24. Loaded as compact numpy arrays (`realtime_recsys/artifacts.py`, about 500 MB in memory); checked identical to the dict version on 1,000 test-day visitors.
- Fallback (decision 0039): free places filled with popular products (days 1-24), each item has `source` "ranker" or "popular". Validation: 0.31% of cases have no candidate, 0.38% fewer than 10.
- `Recommender` (`realtime_recsys/recommender.py`): features cast to float32 like the training rows; same top 10 as `top_k_per_case`. In-process latency (`run_latency.py`, 2,000 test-day visitors): p50 1.8 ms, p95 3.2 ms, p99 4.8 ms (features p99 3.5 ms, model p99 1.5 ms); 0.60% of lists use popular fill.
- API (decisions 0040, 0041): `realtime_recsys/api.py` (POST /events, GET /recommendations/{visitor_id}, GET /health); events in Redis (`RedisEventStore`, last 50 per visitor, 30-minute expiry) when REDIS_URL is set, else in memory. Tests use fakeredis (decision 0042).
- Docker (decisions 0042-0044): Docker Desktop 29.10.1 (per-user, WSL 2; needed `wsl --install --no-distribution` and a restart). `Dockerfile` (python:3.12-slim, libgomp1, uv 0.13.13, `uv sync --frozen --no-default-groups`, models/ inside), `docker-compose.yml` (api + redis:8.12, no persistence). Image layers about 870 MB (Docker shows 1.32 GB); the first build was 2.9 GB because of the uv cache and a recursive chown. `docker compose up`: ready in 6 s, api uses about 650 MB of memory, redis about 21 MB.

### Facts found in phase 9
- Replay load test (decisions 0045-0048): `realtime_recsys/build_replay.py` (20,000 real test-day sessions, median 2 events), `loadtest/locustfile.py` (Locust 2.48.0; each visitor: first page, then POST /events + GET /recommendations per event, 1-3 s apart), run in Docker with `docker compose --profile loadtest run --rm loadtest -u N -t 2m`.
- From Windows, POST /events took 42.6 ms (p50) against 0.9 ms from another container: Docker Desktop's Windows-to-WSL 2 forwarding adds about 40 ms to requests with a body (decision 0046). Never report latency measured from Windows.
- With the api limited to 1 CPU / 2 GB: no failure up to 800 visitors. Capacity (GET p99 < 100 ms, decision 0048) about 227 requests/s (250 visitors, GET p50 5 ms, p99 66 ms), about 113 clicks/s. At 200 visitors: 181 requests/s, GET p99 39 ms. Saturation about 310 requests/s (about 3.2 ms CPU per request); then latency grows (p99 2.3 s at 800 visitors). Memory 615-710 MB; Redis under 4% CPU; Locust about 20% CPU.

### Facts found in phase 10
- Oracle Cloud Always Free (decision 0049), home region Saudi Arabia West (Jeddah). Instance VM.Standard.A1.Flex, 2 OCPU / 12 GB, Ubuntu 24.04 aarch64, 45 GB disk (decision 0050). Public IP 80.225.71.193 (ephemeral; the console wizard could not assign it with a new VCN, it was added afterwards on the VNIC). SSH: `ssh -i ~/.ssh/oracle-recsys.key ubuntu@80.225.71.193` (key outside the project, never in git).
- Docker 29.10.1 and Compose v5.8.1 on the server (official apt repository). The image is built on the server (decision 0051): `git clone` + `models/` copied with `scp` (222 MB in 16 s, sha256 checked).
- Model loading peaks at about 3.7 GB (cgroup memory.peak 3,693 MiB) then settles at about 620 MiB. With `mem_limit: 2g` the api was OOM-killed in a loop on the server; it worked on the laptop only because Docker Desktop has swap. `mem_limit: 5g` (decision 0052).
- Public access (decision 0053): https://realtime-recsys.duckdns.org through Caddy 2.11.9 (`docker compose --profile public up -d`, `.env` with DOMAIN on the server). Let's Encrypt certificate obtained automatically; http redirects to https (308). Port 8000 published on 127.0.0.1 only, because Docker-published ports bypass the host's iptables. Oracle Security List opens 22, 80, 443. duckdns.org is in the Public Suffix List (own Let's Encrypt limit); sslip.io is not.
- Server differences found: no swap (above), and bind mounts keep host permissions (the Locust container could not write to `reports/loadtest` until it was made writable).
- Load test on the server (same ramp, Locust on the server, api:8000 directly, no failures): 100 visitors 89.5 requests/s, GET p50 9 ms / p99 63 ms; 200 visitors 174.7 requests/s, GET p99 270 ms. Capacity at least 89.5 requests/s; saturation about 192 requests/s (about 5.2 ms CPU per request, an A1 core is about 1.6 times slower than the laptop). Memory 633-661 MiB.
- CI/CD (decision 0054): `.github/workflows/ci.yml` job `deploy` runs after `checks`, only on push to main: ssh with a deploy key (`~/.ssh/oracle-recsys-deploy`, fingerprint SHA256:WOV/ThOc...) that is a forced command (`restrict`) on the server and can only run `scripts/deploy.sh` (reset to origin/main, `docker compose --profile public up -d --build`, prune images), then waits for https `/health`. Server host key pinned in the workflow. Secret `DEPLOY_SSH_KEY` = the private key as one base64 line (seven pasted lines broke twice). A new server needs one manual `git pull` first.
- Monitoring (decision 0055): `/metrics` (`realtime_recsys/monitoring.py`, prometheus-client 0.26.0; requests by route template and status, latency histogram, visitor events, recommended items by source, process memory/CPU), blocked in Caddy (404). Prometheus v3.16.0 (15 s scrape, 15 days) and Grafana 13.4.0 with a dashboard provisioned from `monitoring/` (profile `monitoring`). Grafana only through an ssh tunnel: `ssh -i ~/.ssh/oracle-recsys.key -L 3000:localhost:3000 ubuntu@80.225.71.193`. Light test through the public URL (20 visitors, 5 min, no failures): Locust GET p50 10 ms / p99 34 ms; Prometheus inside the api p50 7.4 ms / p99 24.4 ms (the gap is HTTPS, Caddy and network). Popular share 19.3% in that test, because every replayed visitor starts with an empty first page.
- Idle reclamation (decision 0056): the free A1 quota is 2 OCPU / 12 GB (decision 0050 had 4 / 24 from memory, corrected). Oracle may reclaim an instance idle for 7 days (CPU p95, network and memory all under 20%); at 12 GB memory use was 13.7%. Memory reduced to 6 GB: 25.9% used after a reboot.
- A reboot showed Redis had no restart policy (the api fell back to popular products, `"store": false`); fixed, and a second reboot brought all five services back alone.

### Facts found in phase 11
- The store runs on the same server behind Caddy (decision 0058): https://realtime-recsys.duckdns.org/ redirects to `/store/`; Streamlit 1.68.0 with `--server.baseUrlPath store`, profile `public`, image 869 MB, about 56 MiB of memory when idle, `mem_limit 512m`.
- The store reads its own catalog (decision 0059, hydration): the api returns product ids, `data/store/catalog.parquet` (built by `realtime_recsys/catalog.py`, days 1-24, not in git, copied with scp) gives brand, category, median price and `n_events`. 156,383 products; 44.3% have a category name, 73.7% a brand; 125 categories, 120 with at least 12 products.
- Page design (decision 0060): browse 12 popular products of a chosen category, 10 recommendations on the right, View / Add to cart, random visitor id and "New visitor". Code in `store/app.py`, `store/Dockerfile`; 4 AppTest tests in `tests/test_store.py` (108 tests in total).
- Tested in a real browser on the live site: clicks go through HTTPS, Caddy and the WebSocket, and the recommendations follow them. Amazon pictures rejected (different products); a clearer page postponed. Known limits: no product names or pictures in the data, about 4 of 10 recommendations visible on screen.

### Facts found in phase 12
- README in layers (decision 0061): the top for a quick reader (one sentence, demo link, test Recall@10 table, latency), then sections for engineers (data and evaluation, models, serving, load testing, deployment and monitoring, limits, how to run, layout); details are links to `docs/decisions/` (62 records), not copies.
- Architecture diagram in Mermaid inside the README (decision 0062), rendered by GitHub; checked by the student.
- The README states that the test number (0.5137) belongs to ranker v3 and that the served v5 is better on validation only. No Grafana screenshot (the student's choice).

## Phases (strict order)

0. **Project setup:** template, uv, ruff, pre-commit, pytest, GitHub Actions. Done.
1. **Data:** CSV to Parquet, cleaning (duplicates, zero prices). Done.
2. **EDA:** user activity distribution, returning users across weeks, size of the real test set. Done.
3. **Split and evaluation:** temporal split (no future data in training), Recall@10, NDCG@10, tested with pytest on hand-computed cases. Done.
4. **Baselines:** popularity and item-based collaborative filtering (item-CF). These are the numbers to beat. Done. Deferred to phase 7: results for purchase-only answers (promised in decision 0011), new versus returning visitors, and the failure analysis (recall by input length, answers missing from train, coverage, share of the top 100 products) in a future decision.
5. **Candidate retrieval:** measured by Recall@300 (decision 0022). ALS tried and rejected; item-CF (500 neighbors) is the retriever. Two-tower delayed until after the ranker (decision 0023), kept only if it adds value at the same budget; FAISS only if a vector model enters the system. Done: candidates come from `candidates()` in `realtime_recsys/item_cf.py`.
6. **Ranking:** LightGBM with features computed by shared code in `realtime_recsys/` (avoid training-serving skew). Done: lambdarank with `FINAL_FEATURES` (version 3), validation Recall@10 0.5002 against 0.4242 for item-CF.
7. **Rules, full evaluation, ablations, error analysis.** All experiments tracked in MLflow. Done: test Recall@10 0.5137 (v3); final features v5 (validation 0.5108); no business rule.
8. **Serving:** FastAPI + Redis + Docker. Done: `docker compose up` (api + redis), in-process p99 4.8 ms, 98 tests, CI green (the image is built locally only, models/ is not in git).
9. **Load testing:** event replay simulator + Locust; measure p50/p99 latency and throughput. Done: on 1 CPU / 2 GB, capacity about 227 requests/s (GET p99 66 ms), saturation about 310 requests/s, no failures.
10. **Deployment and monitoring:** cloud VM, CI/CD, latency/error dashboard. Done: Oracle Always Free (2 OCPU / 6 GB, Jeddah), https://realtime-recsys.duckdns.org through Caddy, deploy from GitHub Actions after the checks, Prometheus + Grafana (ssh tunnel), outside health check every 15 minutes; capacity on the server at least 89.5 requests/s (GET p99 63 ms), public GET p50 10 ms / p99 34 ms at light load.
11. **Demo store:** Streamlit UI calling the deployed API. Done: https://realtime-recsys.duckdns.org (redirects to /store/), category browsing, recommendations update after each click, tested in a real browser.
12. **Documentation:** README with problem, architecture diagram, results, latency numbers, demo link. Done: layered README with a Mermaid diagram and links to the decision records. All phases are complete.

Do not move to the next phase until the current one meets its exit criteria and I confirm.

## Rules

- Python 3.12, managed with uv. Dependencies via `uv add` (runtime) and `uv add --dev` (development only).
- Never commit data, models, or `.venv/`. Check `git status` before every commit.
- Reusable code goes in `realtime_recsys/`. Notebooks are only for exploration.
- No model before a trusted evaluation; no service before an evaluated model.
- Every model must be compared against the baselines on the same split and metrics.
- Prefer the simplest option that solves the problem. Any added component must have a stated reason.
