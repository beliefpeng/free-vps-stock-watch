import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stock_watch import (extract_path, evaluate, check_target,
                         webhook_payload, load_state, run_once)


def test_extract_path_nested():
    data = {"regions": {"eu": {"available": True}}, "items": [{"n": 3}]}
    assert extract_path(data, "regions.eu.available") is True
    assert extract_path(data, "items.0.n") == 3
    assert extract_path(data, "regions.us.available") is None
    assert extract_path(data, "missing") is None


def test_evaluate_operators():
    assert evaluate(5, {"op": "gt", "value": 0}) is True
    assert evaluate(0, {"op": "gt", "value": 0}) is False
    assert evaluate("open", {"op": "eq", "value": "open"}) is True
    assert evaluate(None, {"op": "truthy"}) is False
    assert evaluate(1, {"op": "truthy"}) is True


def test_check_target_with_fake_fetch():
    target = {"name": "t", "url": "https://example.com/stock",
              "path": "remaining", "condition": {"op": "gt", "value": 0}}
    available, detail = check_target(target, fetch=lambda url: {"remaining": 2})
    assert available is True and "2" in detail
    available, _ = check_target(target, fetch=lambda url: {"remaining": 0})
    assert available is False


def test_webhook_payload_covers_slack_and_discord():
    payload = webhook_payload("back in stock")
    assert payload["text"] == "back in stock"      # Slack-style
    assert payload["content"] == "back in stock"   # Discord-style


def test_load_state_tolerates_corrupt_file(tmp_path):
    state_file = tmp_path / "state.json"
    assert load_state(state_file) == {}            # missing
    state_file.write_text('{"a": tru', encoding="utf-8")
    assert load_state(state_file) == {}            # truncated JSON
    state_file.write_text('["not", "a", "dict"]', encoding="utf-8")
    assert load_state(state_file) == {}            # wrong type
    state_file.write_text('{"a": true}', encoding="utf-8")
    assert load_state(state_file) == {"a": True}


def test_outage_does_not_fake_a_restock():
    # Endpoint down while stock was available, then back up still
    # available: no event, state untouched. An outage is not "sold out".
    config = {"targets": [{"name": "t", "url": "https://example.com/stock",
                           "path": "remaining",
                           "condition": {"op": "gt", "value": 0}}]}
    state = {"t": True}

    def down(url):
        raise TimeoutError("timed out")

    assert run_once(config, state, fetch=down) == []
    assert state == {"t": True}
    assert run_once(config, state, fetch=lambda url: {"remaining": 2}) == []
    # A real unavailable -> available transition still fires once.
    assert run_once(config, state, fetch=lambda url: {"remaining": 0}) == []
    events = run_once(config, state, fetch=lambda url: {"remaining": 1})
    assert len(events) == 1 and "back in stock" in events[0]
