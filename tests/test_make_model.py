import copy
import json
from types import SimpleNamespace

import pytest
import yaml
from PIL import Image, ImageDraw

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


def traced(*points):
    return answer(shape="outline", size=[0.2, [list(p) for p in points]])


def photo(tmp_path):  # สี่เหลี่ยมเทาบนพื้นขาว กินพื้นที่ 200-800
    im = Image.new("RGB", (500, 500), "white")
    ImageDraw.Draw(im).rectangle((100, 100, 400, 400), fill=(90, 90, 90))
    im.save(tmp_path / "queue" / "images" / "a.webp")


GOOD = ((200, 200), (800, 200), (800, 800), (200, 800))
POOR = ((200, 200), (400, 200), (400, 400), (200, 400))


def test_wrong_outline_is_retried_and_saved_in_model_units(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch, traced(*POOR), traced(*GOOD))
    photo(tmp_path)
    saved = json.loads(mm.make_model(tmp_path, "a", "", "k").read_text(encoding="utf-8"))
    assert len(calls) == 2 and "เส้นขอบตรง" in calls[1]["contents"][0]["parts"][0]["text"]
    assert saved["outline_match"] > 0.9
    assert saved["parts"][0]["size"][1][0] == [-2.4, 2.4]


def test_never_matching_keeps_best_and_cannot_dodge_with_box(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch, traced(*POOR), answer(), answer())
    photo(tmp_path)
    saved = json.loads(mm.make_model(tmp_path, "a", "", "k").read_text(encoding="utf-8"))
    assert len(calls) == 3 and saved["parts"][0]["shape"] == "outline"


def test_previous_model_is_sent_back_in_image_coordinates(tmp_path, monkeypatch):
    calls = setup(tmp_path, monkeypatch, traced(*GOOD), traced(*GOOD))
    photo(tmp_path)
    mm.make_model(tmp_path, "a", "", "k")
    mm.make_model(tmp_path, "a", "แก้", "k")
    assert "[800, 800]" in calls[1]["contents"][0]["parts"][0]["text"]
