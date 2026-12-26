from src.products import Product
from src.trends import fetch_trends, rank


def p(id, name, topic):
    return Product(id, name, topic, "https://x", __import__("pathlib").Path("a.jpg"), False, [])


def test_rank_prefers_trending_match():
    items = [p("a", "พาวเวอร์แบงค์", "แบตสำรอง"), p("b", "หูฟัง", "หูฟังไร้สาย")]
    assert rank(items, ["หูฟังไร้สาย ลดราคา"]).id == "b"


def test_rank_falls_back_to_first_unused():
    items = [p("a", "x", "y"), p("b", "z", "w")]
    assert rank(items, []).id == "a"
    assert rank(items, ["ไม่ตรงอะไรเลย"]).id == "a"


def test_fetch_trends_empty_on_error(monkeypatch):
    from src import trends

    monkeypatch.setattr(trends.requests, "get", lambda *a, **k: (_ for _ in ()).throw(trends.requests.RequestException()))
    assert fetch_trends("https://x") == []
