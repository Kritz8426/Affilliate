import pytest

from src.script import CTA, Scene, Script, ScriptError, validate


GRAPHIC = {"shape": "gear", "label": "ตัวอย่าง", "arrow": "right", "color": "#4de3c7"}


def make(text, terms):
    scenes = [Scene(text, None, GRAPHIC), Scene(CTA, None, None)]
    return Script(scenes, "เรื่องเล่าของสินค้า", terms, ["https://x"])


def test_allows_technical_term():
    validate(make("เทคโนโลยี Bluetooth เกิดขึ้นเพื่อตัดสาย", ["Bluetooth"]))


def test_rejects_english_sentence():
    with pytest.raises(ScriptError):
        validate(make("This product was invented long ago", []))


def test_rejects_too_much_english_even_if_listed():
    words = "This product was invented long ago".split()
    with pytest.raises(ScriptError):
        validate(make(" ".join(words), words))


def test_rejects_other_language():
    with pytest.raises(ScriptError):
        validate(make("ร่มเกิดขึ้นที่ 中国 เมื่อนานมาแล้ว", []))


def test_rejects_missing_ending():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes.pop()
    with pytest.raises(ScriptError):
        validate(script)


def test_requires_graphic_on_non_final_scenes():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes[0].graphic = None
    with pytest.raises(ScriptError):
        validate(script)


def test_rejects_bad_graphic_shape():
    script = make("ร่มมีมานานแล้ว", [])
    script.scenes[0].graphic = {**GRAPHIC, "shape": "airplane"}
    with pytest.raises(ScriptError):
        validate(script)
