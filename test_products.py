import pytest
import yaml

from src.products import QueueError, load_queue, mark_used, next_product

ITEM = {"id": "a", "name": "ร่ม", "topic": "ร่ม", "link": "https://x", "image": "a.jpg"}


@pytest.fixture
def make_queue(tmp_path):
    def make(items):
        (tmp_path / "images").mkdir(exist_ok=True)
        (tmp_path / "images" / "a.jpg").write_bytes(b"x")
        path = tmp_path / "products.yaml"
        path.write_text(yaml.safe_dump(items, allow_unicode=True), encoding="utf-8")
        return path

    return make


def test_empty_queue(make_queue):
    with pytest.raises(QueueError, match="เติมคิว"):
        next_product(load_queue(make_queue([])))


def test_missing_image(make_queue):
    with pytest.raises(QueueError, match="missing.jpg"):
        load_queue(make_queue([{**ITEM, "image": "missing.jpg"}]))


def test_missing_field(make_queue):
    with pytest.raises(QueueError, match="link"):
        load_queue(make_queue([{k: v for k, v in ITEM.items() if k != "link"}]))


def test_mark_used(make_queue):
    path = make_queue([ITEM])
    assert next_product(load_queue(path)).sources == []
    mark_used(path, "a")
    with pytest.raises(QueueError, match="เติมคิว"):
        next_product(load_queue(path))
