import pytest

from src.script import CTA, Scene, Script, ScriptError, validate


def make(text, terms):
    scenes = [Scene(text, "a scene"), Scene(CTA, None)]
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
