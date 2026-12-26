# Changelog

## 0.2.1 — 2026-12-26

- Fix: a failed fetch (timeout, DNS, bad JSON) no longer counts as
  "unavailable". The last known state is kept, so an endpoint outage
  followed by recovery no longer fires a false restock alert.
- Add GitHub Actions CI (Python 3.9 and 3.12) and a status badge.

## 0.2.0 — 2026-12-26

- Slack- and Discord-style webhook payloads from one `webhook_url`.
- Corrupt or truncated state file starts fresh instead of crashing.
- `--interval` validated; descriptive User-Agent.

## 0.1.0 — 2026-12-13

- Initial release: poll JSON stock endpoints, dotted-path extraction,
  condition operators, notify only on unavailable -> available.
