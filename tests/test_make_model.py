import copy
import json
from types import SimpleNamespace

import pytest
import yaml

from src import make_model as mm
from src.models import ModelError
from tests.test_models import PART


def setup(tmp_path, monkeypatch, *answers):
    (tmp_path / "queue" / "images").mkdir(parents=True)
    (tmp_path / "queue" / "images" / "a.webp").write_bytes(b"img")
    item = {"id": "a", "name": "ร่ม", "topic": "ร่ม", "link": "https://x", "image": "a.webp"}
    (tmp_path / "queue" / "products.yaml").write_text(yaml.safe_dump([item], allow_unicode=True), encoding="utf-8")
    (tmp_path / "config.yaml").write_text("text_model: m1\ntrusted_domains: []\n")
    monkeypatch.setattr(mm, "find_sources", lambda *a: [SimpleNamespace(url="https://s", text="ข้อมูล")])
    calls, replies = [], list(answers)

    def post(url, **kwargs):
        calls.append(kwargs["json"])
        status, body = replies.pop(0)
        text = json.dumps(body)
        return SimpleNamespace(status_code=status, ok=status == 200, text=text,
                               json=lambda: {"candidates": [{"content": {"parts": [{"text": text}]}}]})

    monkeypatch.setattr(mm.retry, "post", post)
    return calls


def answer(**change):
    return 200, {"approved": True, "parts": [{**copy.deepcopy(PART), **change}]}


def test_forces_unapproved_and_sends_photo(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch, answer())
    path = mm.make_model(tmp_path, "a", "", "k")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["approved"] is False and saved["product_id"] == "a"
    assert calls[0]["contents"][0]["parts"][1]["inline_data"]["mime_type"] == "image/webp"


def test_unknown_product_writes_nothing(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch)
    with pytest.raises(ModelError):
        mm.make_model(tmp_path, "../x", "", "k")
    assert not calls and not (tmp_path / "models").exists()


@pytest.mark.parametrize("wrong", [{"shape": "airplane"}, {"source": "https://made-up"}])
def test_retries_invalid(tmp_path, monkeypatch, wrong):
    calls = setup(tmp_path, monkeypatch, answer(**wrong), answer())
    mm.make_model(tmp_path, "a", "", "k")
    assert len(calls) == 2


def test_note_sends_previous_model(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch, answer(), answer())
    mm.make_model(tmp_path, "a", "", "k")
    mm.make_model(tmp_path, "a", "หัวใหญ่ไป", "k")
    prompt = calls[1]["contents"][0]["parts"][0]["text"]
    assert "หัวใหญ่ไป" in prompt and '"body"' in prompt


def test_all_attempts_fail_keeps_old_file(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, answer(), *[answer(shape="x")] * 3)
    old = mm.make_model(tmp_path, "a", "", "k").read_text(encoding="utf-8")
    with pytest.raises(ModelError):
        mm.make_model(tmp_path, "a", "", "k")
    assert (tmp_path / "models" / "a.json").read_text(encoding="utf-8") == old
