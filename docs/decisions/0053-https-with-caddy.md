# 0053: Public access through Caddy with HTTPS

- Status: accepted
- Date: 2026-12-10

## Problem
The api runs on the server but only the server itself can reach it. The demo
store (phase 11) and README readers need a public address. Every open port is
exposed to the whole internet, where bots scan servers all the time.

## Options considered
1. Open port 8000 directly, plain HTTP (`http://<ip>:8000`): simplest, but no
   encryption, browsers show "Not secure", uvicorn faces the internet directly,
   and the address is a bare IP.
2. Caddy reverse proxy with automatic HTTPS and a free hostname: real
   Let's Encrypt certificates requested and renewed by Caddy, a few lines of
   config, port 8000 stays closed (Caddy reaches the api over the Docker
   network). The usual production pattern. Costs one small container and opening
   ports 80 and 443.
3. Cloudflare Tunnel: no open ports at all, but a stable address needs a domain
   we own (money); the free `trycloudflare.com` address changes on every restart.

## Decision
Option 2: Caddy in front of the api, with a free DuckDNS hostname.

## Why
Real HTTPS at no cost, the api stays behind the proxy, and the skill (reverse
proxy, TLS certificates, open only what is needed) is used in every production
system.

Hostname: `sslip.io` (a hostname built from the IP) is not in the Public Suffix
List, so all its users share Let's Encrypt's limit of 50 certificates per
registered domain every 7 days; issuance could fail because of others.
`duckdns.org` is in the list (checked 2026-12-10), so our subdomain has its own
limit.

## Consequences
- Open ports: 22 (ssh), 80 (certificate challenge and redirect), 443 (HTTPS).
  Port 8000 is no longer published.
- The DuckDNS hostname points to the instance's ephemeral IP; if the instance is
  recreated, the IP changes and the DuckDNS record must be updated.
- Caddy's data volume holds the certificate; deleting it repeatedly would hit
  the limit of 5 certificates per exact hostname every 7 days.
- No login and no rate limiting for now: each visitor keeps at most 50 events for
  30 minutes and there is no personal data. Revisit if monitoring shows abuse.
