from src import retry


class Reply:
    def __init__(self, status):
        self.status_code = status


def fake(monkeypatch, statuses):
    replies, waits = iter(statuses), []
    monkeypatch.setattr(retry.requests, "post", lambda *a, **k: Reply(next(replies)))
    monkeypatch.setattr(retry.time, "sleep", waits.append)
    return waits


def test_retries_busy_server(monkeypatch):
    waits = fake(monkeypatch, [503, 503, 200])
    assert retry.post("u").status_code == 200
    assert waits == [20, 60]


def test_gives_up_after_last_wait(monkeypatch):
    waits = fake(monkeypatch, [503] * 4)
    assert retry.post("u").status_code == 503
    assert waits == [20, 60, 120]


def test_quota_is_not_retried(monkeypatch):
    waits = fake(monkeypatch, [429])
    assert retry.post("u").status_code == 429
    assert waits == []


def test_timeout_is_retried(monkeypatch):
    calls = iter([retry.requests.Timeout(), Reply(200)])

    def post(*a, **k):
        item = next(calls)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(retry.requests, "post", post)
    monkeypatch.setattr(retry.time, "sleep", lambda s: None)
    assert retry.post("u").status_code == 200
