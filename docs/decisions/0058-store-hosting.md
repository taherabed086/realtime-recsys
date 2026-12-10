# 0058: The demo store runs on the same server, behind Caddy

- Status: accepted
- Date: 2026-12-10

## Problem
The demo store (Streamlit, phase 11) needs a place to run and a public address,
and it needs the product details it shows (category, brand, price), which live
in `products.parquet` on the server, not in git.

## Options considered
1. Same Oracle server: one more container behind Caddy (for example
   `https://realtime-recsys.duckdns.org/store`). HTTPS, automatic deployment and
   monitoring already exist; the product file is already there; no new account;
   memory use rises a little (further from the idle threshold, decision 0056).
   Costs: the store and the api share one machine (one failure stops both) and
   about 150-250 MB of memory.
2. Streamlit Community Cloud: made for Streamlit, deploys from GitHub, the UI and
   the api on separate machines. Costs a new account, the product data must reach
   it another way, and free apps may sleep after a period without visits (not
   checked).
3. Hugging Face Spaces: well known in ML; about the same costs as option 2.

## Decision
Option 1.

## Why
Everything built in phase 10 serves the store at once and for free, and nobody
opening the link meets a sleeping page. The separation the project asks for
stays real in the software: two containers that talk only over HTTP; the store
never touches Redis or the models.

## Consequences
- One more service in `docker-compose.yml` (profile `public`) and one more route
  in the Caddyfile.
- The store calls the api inside the Docker network (`http://api:8000`).
- If the server stops, the store stops with it; the outside check (decision 0057)
  reports it.
