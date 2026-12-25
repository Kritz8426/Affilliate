import base64
import io
import wave

import pytest

from src import images, retry, tts  # noqa: F401
from src.script import QuotaError


class Reply:
    def __init__(self, status=200, data=None):
        self.status_code = status
        self.ok = status < 400
        self.data = data
        self.text = ""

    def json(self):
        return self.data


def test_tts_quota(monkeypatch, tmp_path):
    monkeypatch.setattr(tts.requests, "post", lambda *a, **k: Reply(429))
    with pytest.raises(QuotaError):
        tts.speak("สวัสดี", tmp_path / "a.wav", "k", "m", "Kore")


def test_image_quota(monkeypatch, tmp_path):
    monkeypatch.setattr(images.requests, "post", lambda *a, **k: Reply(429))
    with pytest.raises(QuotaError):
        images.draw("a cat", tmp_path / "a.jpg", "id", "t", "m")


def test_tts_returns_seconds(monkeypatch, tmp_path):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\0\0" * 48000)
    audio = base64.b64encode(buf.getvalue()).decode()
    body = {"candidates": [{"content": {"parts": [{"inlineData": {"data": audio}}]}}]}
    monkeypatch.setattr(tts.requests, "post", lambda *a, **k: Reply(data=body))
    assert tts.speak("สวัสดี", tmp_path / "a.wav", "k", "m", "Kore") == 2.0


def test_image_prompt_forbids_text(monkeypatch, tmp_path):
    sent = {}

    def post(*a, **k):
        sent.update(k["json"])
        return Reply(data={"result": {"image": base64.b64encode(b"jpg").decode()}})

    monkeypatch.setattr(images.requests, "post", post)
    out = images.draw("a cat", tmp_path / "a.jpg", "id", "t", "m")
    assert "no text, no letters, no logos" in sent["prompt"]
    assert out.read_bytes() == b"jpg"


def test_speak_many_one_call_proportional_split(monkeypatch, tmp_path):
    import wave as wavemod

    calls = []

    def fake_speak(text, out, *a):
        calls.append(text)
        with wavemod.open(str(out), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(b"\0\0" * 24000 * 10)  # 10 วินาทีรวม
        return 10.0

    monkeypatch.setattr(tts, "speak", fake_speak)
    paths = tts.speak_many(["ab", "abcd"], tmp_path, "k", "m", "v")
    assert len(calls) == 1 and calls[0] == "ab\n\nabcd"
    durs = []
    for p in paths:
        with wavemod.open(str(p), "rb") as w:
            durs.append(w.getnframes() / w.getframerate())
    assert abs(durs[0] - 10 * 2 / 6) < 0.05
    assert abs(durs[1] - 10 * 4 / 6) < 0.05
    assert abs(sum(durs) - 10) < 0.05
