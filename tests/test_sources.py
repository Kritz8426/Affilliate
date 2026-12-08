from pathlib import Path

import pytest

from src import sources
from src.products import Product

T = ["go.th", "ac.th", "gov", "edu", "britannica.com", "si.edu"]
B = "https://www.britannica.com/technology/umbrella"
W = "https://th.wikipedia.org/wiki/x"


@pytest.mark.parametrize("url,tier", [
    (B, 2),
    (W, 3),
    ("https://britannica.com.fake.net/x", None),
    ("https://someblog.com/gov", None),
])
def test_tier(url, tier):
    assert sources.tier_of(url, T) == tier


def product(links=()):
    return Product("a", "ร่ม", "ร่ม", "https://x", Path("a.jpg"), False, list(links))


def fake(monkeypatch, found, wiki):
    monkeypatch.setattr(sources, "search_urls", lambda *a: found)
    monkeypatch.setattr(sources, "wiki_urls", lambda *a: wiki)
    monkeypatch.setattr(sources, "fetch_page", lambda url: (url, "ข้อความ"))


def run(p):
    return [(s.url, s.tier) for s in sources.find_sources(p, "k", "m", T)]


def test_trusted_beats_wikipedia(monkeypatch):
    fake(monkeypatch, [W, B], [W])
    assert run(product()) == [(B, 2)]


def test_wikipedia_last_resort(monkeypatch):
    fake(monkeypatch, ["https://someblog.com/a"], [W])
    assert run(product()) == [(W, 3)]


def test_owner_link_first(monkeypatch):
    fake(monkeypatch, [B], [W])
    assert run(product(["https://maker.com/story"])) == [("https://maker.com/story", 1)]


def test_nothing_found(monkeypatch):
    fake(monkeypatch, [], [])
    with pytest.raises(sources.SourceError):
        run(product())


def test_quota_error_shows_google_reason(monkeypatch):
    class Reply:
        status_code = 429
        ok = False
        text = "limit: 0, model: m"

    monkeypatch.setattr(sources.requests, "post", lambda *a, **k: Reply())
    with pytest.raises(sources.QuotaError, match="limit: 0"):
        sources.search_urls("ร่ม", "k", "m")
