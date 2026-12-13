import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stock_watch import extract_path, evaluate, check_target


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
