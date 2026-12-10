# realtime-recsys

A real-time product recommendation service, built like a production system: the
10 recommendations are recomputed from a visitor's clicks at the moment they
click, from a retrieval + ranking pipeline trained on 42 million real
e-commerce events.

**Live demo:** https://realtime-recsys.duckdns.org (click a product, watch the list on the right change)

| | Recall@10 on held-out test days |
|---|---|
| Popularity baseline | 0.1031 |
| Item-based collaborative filtering | 0.4354 |
| **This system (item-CF retrieval + LightGBM ranker)** | **0.5137** (+18% over item-CF) |

Served on one free cloud VM: **p99 4.8 ms** inside the process, **p50 10 ms / p99 34 ms**
through the public HTTPS URL at light load, no failures up to saturation in load tests.

## Architecture

```mermaid
flowchart LR
    browser([Visitor browser]) -->|HTTPS| caddy

    subgraph server["Oracle Cloud A1 · 2 OCPU / 6 GB · Docker Compose"]
        caddy[Caddy<br/>HTTPS, Let's Encrypt]
        caddy -->|/store| store[Streamlit store]
        caddy -->|/events, /recommendations| api
        store -->|POST /events<br/>GET /recommendations| api
        subgraph api["FastAPI recommendation api"]
            direction TB
            retrieve[item-CF retrieval<br/>~300 candidates] --> rank[LightGBM ranker<br/>17 features] --> fill[popular fill<br/>if fewer than 10]
        end
        api <-->|last 50 events,<br/>30 min expiry| redis[(Redis)]
        prometheus[Prometheus] -->|scrape /metrics| api
        grafana[Grafana] --> prometheus
    end

    subgraph local["Local PC · RTX 5070"]
        data[(REES46 Oct 2019<br/>42M events)] --> train[item-CF tables, transitions,<br/>LightGBM training, MLflow] --> models[(models/)]
    end

    models -.->|scp| api
    github[GitHub Actions<br/>tests → deploy over ssh<br/>uptime check] -.-> server
```

1. Each click is sent to `POST /events` and stored in Redis (the visitor's last 50 events).
2. `GET /recommendations/{visitor_id}` reads those events and builds the visitor's
   representation **at request time**; nothing is precomputed per visitor, so new
   visitors get personal recommendations from their first click.
3. Item-CF retrieves about 300 candidates from the products the visitor touched;
   a LightGBM lambdarank model orders them; popular products fill any empty place.

Every choice in this project has a short decision record in
[docs/decisions/](docs/decisions/) (62 records): the problem, the options, the
trade-offs and why one was chosen. Links below point to the main ones.

## Data and evaluation

- **Data:** [REES46 "eCommerce behavior data from multi category store"](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store),
  October 2019: 42.4M events (view 96%, cart 2%, purchase 2%), 3.0M users,
  167K products with category, brand and price (no names or pictures).
  Cleaned to 42.3M events (duplicates and non-positive prices removed,
  [0005](docs/decisions/0005-drop-zero-price-rows.md), [0006](docs/decisions/0006-drop-duplicate-rows.md)).
- **Temporal split** ([0013](docs/decisions/0013-train-validation-test-split.md)):
  train days 1-17, validation 18-24, test 25-31. No future data is used for training.
- **Test case** ([0010](docs/decisions/0010-session-as-test-unit.md),
  [0014](docs/decisions/0014-answer-is-first-cart-or-purchase.md),
  [0015](docs/decisions/0015-input-stops-before-first-touch-of-the-answer.md)):
  a session; the answer is the first product put in the cart or bought; the input is
  every event **before the first touch of that product** (99.88% of answers were viewed
  before the cart, so stopping at the cart would leak the answer).
  64,838 test cases, 83,288 validation cases.
- **Metrics:** Recall@10 and NDCG@10, tested against hand-computed cases.
  Products already in the input are not recommended ([0018](docs/decisions/0018-item-cf-baseline.md)).

## Models

| Step | Result (validation unless stated) | Records |
|---|---|---|
| Popularity | Recall@10 0.0995 | [0017](docs/decisions/0017-popularity-baseline-all-days.md) |
| Item-CF (co-occurrence in sessions) | Recall@10 0.4242 | [0018](docs/decisions/0018-item-cf-baseline.md) |
| ALS matrix factorization | **rejected**: Recall@10 0.289 vs item-CF 0.422 on the same cases; adds nothing as a second retriever at the same budget | [0019](docs/decisions/0019-als-setup.md), [0020](docs/decisions/0020-als-results-and-two-tower.md) |
| Retriever: item-CF, 500 neighbors | Recall@300 0.8385 (the ranker can only order what it receives) | [0022](docs/decisions/0022-retriever-goal.md) |
| Ranker v3: LightGBM lambdarank, 15 features | Recall@10 0.5002; **test 0.5137** | [0029](docs/decisions/0029-ranker-lambdarank.md)-[0031](docs/decisions/0031-ranker-match-features.md), [0036](docs/decisions/0036-final-test-evaluation.md) |
| Ranker v5 (served): + sequential transition features | Recall@10 0.5108 | [0037](docs/decisions/0037-transition-features.md) |

- Features were added in groups and each group was kept only if it helped: item-CF
  scores, product popularity and cart rate, match with the last product (category,
  brand, price), transitions. Ablations show every kept group adds value on its own;
  session-length features added nothing and were dropped ([0032](docs/decisions/0032-ranker-session-features.md)).
- The test days were used **once**, for v3 ([0036](docs/decisions/0036-final-test-evaluation.md)).
  v5 was found afterwards, so its gain is a validation result only.
- Error analysis: the ranker puts 59.8% of reachable answers in the top 10 (item-CF 50.8%);
  it works as well for new visitors (0.506) as for returning ones (0.497).
  A diversity rule was measured and not adopted ([0035](docs/decisions/0035-no-diversity-rule.md)).
- All experiments are tracked in MLflow ([0033](docs/decisions/0033-mlflow-local-tracking.md)).

## Serving

- **FastAPI** with three routes: `POST /events`, `GET /recommendations/{visitor_id}`,
  `GET /health` ([0040](docs/decisions/0040-api-design.md)).
- **Redis** keeps the last 50 events per visitor for 30 minutes ([0041](docs/decisions/0041-visitor-events-store.md)).
- **Same feature code** for training and serving (`realtime_recsys/ranker_features.py`),
  checked to give the same top 10 as offline evaluation, to avoid training-serving skew.
- Model artifacts (ranker, 34M neighbor pairs, transitions, product table) are loaded
  as compact numpy arrays, about 500 MB in memory ([0038](docs/decisions/0038-serving-artifacts.md)).
- In-process latency on 2,000 real test-day visitors: p50 1.8 ms, p95 3.2 ms, p99 4.8 ms.

## Load testing

Real test-day sessions are replayed with Locust: each visitor loads the first page,
then sends an event and asks for recommendations at each click, 1-3 s apart
([0045](docs/decisions/0045-load-test-replay.md)). Capacity is the highest load with
GET p99 under 100 ms ([0048](docs/decisions/0048-capacity-definition.md)).

| Where | Capacity | Saturation | Failures |
|---|---|---|---|
| Laptop, api limited to 1 CPU | ~227 requests/s (GET p99 66 ms) | ~310 requests/s | none up to 800 visitors |
| Cloud VM (ARM A1 core) | ≥ 89.5 requests/s (GET p99 63 ms) | ~192 requests/s | none |

Lesson recorded on the way: latency measured from Windows through Docker Desktop
adds about 40 ms to requests with a body, so all numbers are measured inside Docker
([0046](docs/decisions/0046-locust-inside-docker.md)).

## Deployment and monitoring

- **Oracle Cloud Always Free** ARM VM, Ubuntu 24.04, Docker Compose
  ([0049](docs/decisions/0049-cloud-provider.md), [0050](docs/decisions/0050-server-size-and-os.md)).
- **Caddy** with automatic HTTPS; the api port is bound to localhost only, because
  Docker-published ports bypass the host firewall ([0053](docs/decisions/0053-https-with-caddy.md)).
- **CI/CD:** GitHub Actions runs ruff and 108 tests, then deploys over ssh with a key
  that can only run the deploy script, and waits for `/health` ([0054](docs/decisions/0054-continuous-deployment.md)).
  A scheduled workflow checks the public URL every 15 minutes ([0057](docs/decisions/0057-outside-health-check.md)).
- **Prometheus + Grafana:** requests by route and status, latency percentiles,
  events by type, share of popular fill, memory and CPU; dashboard provisioned from
  `monitoring/`, reachable only through an ssh tunnel ([0055](docs/decisions/0055-monitoring.md)).
- Found in production, not on the laptop: model loading peaks at 3.7 GB before settling
  at 620 MB, and the server has no swap, so a 2 GB limit was OOM-killed
  ([0052](docs/decisions/0052-api-memory-limit.md)); a reboot showed Redis had no restart policy.

## Limits

- The data has no product names or pictures, so the store shows brand, category and
  price. Pictures from another dataset were rejected: they would show different
  products ([0060](docs/decisions/0060-store-design.md)).
- One month of data from one store; the model is not retrained over time.
- The test number belongs to ranker v3; the served v5 is better on validation only.
- One small VM: about 190 requests/s at saturation, no redundancy.
- The two-tower model is not built yet; it would enter only if it beats item-CF at
  the same candidate budget ([0023](docs/decisions/0023-delay-two-tower.md)).

## How to run

Requires Python 3.12, [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync                                          # dependencies
uv run pytest                                    # tests (no data needed)

# Data: put 2019-Oct.csv from the dataset link above in data/raw/
uv run python -m realtime_recsys.dataset         # CSV -> Parquet
uv run python -m realtime_recsys.clean           # remove duplicates and bad prices
uv run python -m realtime_recsys.run_ranker      # train and evaluate (validation, ~12 min)
uv run python -m realtime_recsys.export_artifacts  # write models/ for serving
uv run python -m realtime_recsys.catalog         # product catalog for the store

docker compose up -d                             # api + redis on http://localhost:8000
docker compose --profile public up -d            # + store and Caddy (set DOMAIN in .env)
```

## Project layout

```
realtime_recsys/   library code: split, metrics, item-CF, ranker features, api, monitoring
  run_*.py         experiments (baselines, ranker, ablations, test, latency)
store/             Streamlit demo store and its Dockerfile
loadtest/          Locust replay load test
monitoring/        Prometheus config and Grafana dashboard
scripts/deploy.sh  deploy script run by GitHub Actions
docs/decisions/    62 decision records
tests/             108 pytest tests
notebooks/         exploration only (EDA)
```

## License

MIT
