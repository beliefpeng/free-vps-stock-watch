# free-vps-stock-watch

[![tests](https://github.com/beliefpeng/free-vps-stock-watch/actions/workflows/test.yml/badge.svg)](https://github.com/beliefpeng/free-vps-stock-watch/actions/workflows/test.yml)

Poll free-tier VPS stock endpoints and get notified the moment a slot opens up.

Many free VPS providers expose a small public JSON endpoint that reports
remaining stock, e.g. `{"remaining": 0}`. Free slots are usually gone within
minutes of a restock, so checking by hand rarely works. This tool polls the
endpoints you configure, extracts a value by dotted path, evaluates a simple
condition, and notifies you only on the unavailable -> available transition.

Pure Python 3.9+ standard library, no dependencies.

## Quick start

```bash
cp config.example.json config.json   # edit targets to your providers
python3 stock_watch.py --config config.json --once      # single check
python3 stock_watch.py --config config.json --interval 300   # poll every 5 min
```

## Configuration

```json
{
  "webhook_url": "https://your-webhook.example/notify",
  "targets": [
    {
      "name": "example-provider-free-micro",
      "url": "https://example.com/api/free-micro/stock",
      "path": "remaining",
      "condition": {"op": "gt", "value": 0}
    }
  ]
}
```

- `path` — dotted path into the JSON response (`regions.eu.available`,
  `items.0.count`).
- `condition.op` — one of `gt`, `gte`, `lt`, `lte`, `eq`, `ne`, `truthy`.
- `webhook_url` — optional; receives a JSON POST on restock carrying the
  message under both `text` (Slack-style) and `content` (Discord-style)
  keys, so either incoming-webhook flavour works as-is.

State is kept in `.stock-watch-state.json` so restarts do not re-notify for
stock that was already available.

## Tests

```bash
python3 -m pytest test_stock_watch.py -q
```

## License

MIT
[![tests](https://github.com/beliefpeng/free-vps-stock-watch/actions/workflows/test.yml/badge.svg)](https://github.com/beliefpeng/free-vps-stock-watch/actions/workflows/
