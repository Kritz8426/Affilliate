import json

import pytest
import yaml

from src import main
from src.script import QuotaError
from tests.test_models import MODEL


def setup_repo(tmp_path, monkeypatch, approved=True):
    (tmp_path / "queue" / "images").mkdir(parents=True)
    (tmp_path / "queue" / "images" / "a.jpg").write_bytes(b"x")
    queue = tmp_path / "queue" / "products.yaml"
    item = {"id": "a", "name": "ร่ม", "topic": "ร่ม", "link": "https://x", "image": "a.jpg"}
    queue.write_text(yaml.safe_dump([item], allow_unicode=True), encoding="utf-8")
    (tmp_path / "config.yaml").write_text("text_model: m\ntrusted_domains: []\n")
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "a.json").write_text(
        json.dumps({**MODEL, "approved": approved}, ensure_ascii=False), encoding="utf-8")
    for name in main.SECRETS:
        monkeypatch.setenv(name, "k")
    return queue


def test_stops_without_approved_model(monkeypatch, tmp_path):
    setup_repo(tmp_path, monkeypatch, approved=False)
    with pytest.raises(RuntimeError, match="อนุมัติ"):
        main.run(tmp_path)


def test_quota_keeps_product_unused(monkeypatch, tmp_path):
    queue = setup_repo(tmp_path, monkeypatch)

    def quota(*args):
        raise QuotaError("หมด")

    monkeypatch.setattr(main, "find_sources", lambda *a: [])
    monkeypatch.setattr(main, "write_script", quota)
    with pytest.raises(QuotaError):
        main.run(tmp_path)
    assert not yaml.safe_load(queue.read_text(encoding="utf-8"))[0].get("used")
