import json
from types import SimpleNamespace

import pytest

from src import retry
from src.script import CTA, Scene, Script, ScriptError, _prompt, _write_with_model, validate
from tests.test_models import MODEL, bad


GRAPHIC = {"view": "whole", "label": "ตัวอย่าง"}


def make(text, terms):
    scenes = [Scene(text, None, GRAPHIC), Scene(CTA, None, None)]
    return Script(scenes, "เรื่องเล่าของสินค้า", terms, ["https://x"])


def test_allows_technical_term():
    validate(make("เทคโนโลยี Bluetooth เกิดขึ้นเพื่อตัดสาย", ["Bluetooth"]), MODEL)


def test_rejects_english_sentence():
    with pytest.raises(ScriptError):
        validate(make("This product was invented long ago", []), MODEL)


def test_rejects_too_much_english_even_if_listed():
    words = "This product was invented long ago".split()
    with pytest.raises(ScriptError):
        validate(make(" ".join(words), words), MODEL)


def test_rejects_other_language():
    with pytest.raises(ScriptError):
        validate(make("ร่มเกิดขึ้นที่ 中国 เมื่อนานมาแล้ว", []), MODEL)


def test_rejects_missing_ending():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes.pop()
    with pytest.raises(ScriptError):
        validate(script, MODEL)


def test_requires_graphic_on_non_final_scenes():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes[0].graphic = None
    with pytest.raises(ScriptError):
        validate(script, MODEL)


def test_rejects_unknown_part():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes[0].graphic = {"view": "focus", "part": "motor"}
    with pytest.raises(ScriptError):
        validate(script, MODEL)


def test_checks_language_of_flow_steps():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes[0].graphic = {"view": "flow", "steps": ["press button", "กาง"]}
    with pytest.raises(ScriptError):
        validate(script, MODEL)


def test_prompt_lists_parts_and_only_usable_views():
    product = SimpleNamespace(name="ร่ม")
    text = _prompt(product, [], MODEL)
    assert "body: ด้ามจับ" in text
    assert "explode" not in text
    assert "explode" in _prompt(product, [], bad(explode=[0, 1, 0]))


def test_prompt_lists_each_part_name_once():
    model = {"parts": [MODEL["parts"][0], {**MODEL["parts"][0], "id": "ring"}]}
    text = _prompt(SimpleNamespace(name="ร่ม"), [], model)
    assert "body: ด้ามจับ" in text and "ring: ด้ามจับ" not in text


@pytest.mark.parametrize("closing", [
    CTA + "ครับ", "คุณล่ะคิดยังไง " + CTA + " นะครับ", "คุณล่ะคิดยังไงครับ",
])
def test_code_owns_the_closing_scene(monkeypatch, closing):
    body = {"scenes": [{"text": "ร่มมีมานานแล้วครับ", "graphic": GRAPHIC},
                       {"text": closing, "graphic": {"view": None, "label": ""}}],
            "caption": "ร่ม", "english_terms": []}
    reply = {"candidates": [{"content": {"parts": [{"text": json.dumps(body)}]}}]}
    monkeypatch.setattr(retry, "post", lambda *a, **k: SimpleNamespace(
        status_code=200, ok=True, json=lambda: reply))
    last = _write_with_model(SimpleNamespace(name="ร่ม"), [], "k", "m", MODEL).scenes[-1]
    assert last.text.endswith(CTA) and last.text.count(CTA) == 1 and last.graphic is None


def test_rejects_script_too_long_for_60_seconds():
    with pytest.raises(ScriptError, match="บทยาว"):
        validate(make("ก" * 700, []), MODEL)
