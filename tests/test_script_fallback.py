from src.script import ScriptError, write_script


def test_falls_back_to_second_model(monkeypatch):
    calls = []

    def fake(product, docs, api_key, model, product_model):
        calls.append(model)
        if model == "bad":
            raise ScriptError("เซิร์ฟเวอร์ไม่ว่าง")
        return "สคริปต์จากโมเดลสำรอง"

    monkeypatch.setattr("src.script._write_with_model", fake)
    result = write_script(None, [], "k", ["bad", "good"], {})
    assert result == "สคริปต์จากโมเดลสำรอง"
    assert calls == ["bad", "good"]


def test_raises_when_all_models_fail(monkeypatch):
    def fake(product, docs, api_key, model, product_model):
        raise ScriptError(f"{model} พัง")

    monkeypatch.setattr("src.script._write_with_model", fake)
    try:
        write_script(None, [], "k", ["a", "b"], {})
        assert False
    except ScriptError as e:
        assert "a พัง" not in str(e) or "ทุกโมเดล" in str(e)
