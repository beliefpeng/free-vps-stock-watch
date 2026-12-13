#!/usr/bin/env python3
"""free-vps-stock-watch: poll free-tier VPS stock endpoints and notify on restock.

Many free VPS providers expose a small public JSON endpoint that reports
remaining stock (e.g. {"remaining": 0}). This tool polls a list of such
endpoints, extracts a value by dotted path, evaluates a simple condition,
and fires a notification only when a target transitions from
unavailable -> available, so you can claim a slot before it disappears.

Standard library only. Python 3.9+.

Usage:
    python3 stock_watch.py --config config.json --once
    python3 stock_watch.py --config config.json --interval 300
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

USER_AGENT = "free-vps-stock-watch/0.1 (+https://github.com/beliefpeng/free-vps-stock-watch)"


def extract_path(data, dotted_path):
    """Return data[a][b][0] for dotted_path 'a.b.0', or None if missing."""
    cur = data
    for part in dotted_path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def evaluate(value, condition):
    """Evaluate a condition dict against an extracted value.

    Supported operators: gt, gte, lt, lte, eq, ne, truthy.
    Example: {"op": "gt", "value": 0} is True when value > 0.
    """
    if value is None:
        return False
    op = condition.get("op", "truthy")
    target = condition.get("value")
    try:
        if op == "gt":
            return value > target
        if op == "gte":
            return value >= target
        if op == "lt":
            return value < target
        if op == "lte":
            return value <= target
        if op == "eq":
            return value == target
        if op == "ne":
            return value != target
        if op == "truthy":
            return bool(value)
    except TypeError:
        return False
    raise ValueError(f"unknown condition op: {op}")


def fetch_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def check_target(target, fetch=fetch_json):
    """Return (available: bool, detail: str) for one configured target."""
    try:
        data = fetch(target["url"])
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return False, f"fetch failed: {exc}"
    value = extract_path(data, target["path"])
    available = evaluate(value, target.get("condition", {"op": "truthy"}))
    return available, f"{target['path']} = {value!r}"


def notify(webhook_url, message):
    if not webhook_url:
        return
    body = json.dumps({"text": message}).encode("utf-8")
    req = urllib.request.Request(webhook_url, data=body,
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": USER_AGENT})
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"webhook failed: {exc}", file=sys.stderr)


def run_once(config, state):
    """Check every target once. Mutates state; returns list of event strings."""
    events = []
    for target in config["targets"]:
        name = target["name"]
        available, detail = check_target(target)
        was = state.get(name, False)
        status = "AVAILABLE" if available else "unavailable"
        print(f"[{time.strftime('%H:%M:%S')}] {name}: {status} ({detail})")
        if available and not was:
            events.append(f"{name} is back in stock ({detail}) - claim it now!")
        state[name] = available
    return events


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="config.json", help="path to config JSON")
    parser.add_argument("--once", action="store_true", help="check once and exit")
    parser.add_argument("--interval", type=int, default=300,
                        help="poll interval in seconds (default 300)")
    parser.add_argument("--state", default=".stock-watch-state.json",
                        help="state file for transition detection")
    args = parser.parse_args(argv)

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    state_path = Path(args.state)
    state = json.loads(state_path.read_text()) if state_path.exists() else {}

    while True:
        for event in run_once(config, state):
            print("*** " + event)
            notify(config.get("webhook_url"), event)
        state_path.write_text(json.dumps(state), encoding="utf-8")
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
