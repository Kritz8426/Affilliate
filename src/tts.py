"""เสียงพากย์ด้วย Gemini 3.8 TTS (ได้ไฟล์ WAV)"""
import base64
import wave
from pathlib import Path

import requests

from src import retry
from src.script import QuotaError


def speak(text: str, out: Path, api_key: str, model: str, voice: str) -> float:
    r = retry.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": api_key},
        json={
            "contents": [{"role": "user", "parts": [{
                "text": text,
                "speech_metadata": {"style": "warm storytelling"},
            }]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"voice": voice}},
            },
        },
        timeout=180,
    )
    if r.status_code == 429:
        raise QuotaError("โควตาเสียง Gemini หมด")
    if not r.ok:
        raise RuntimeError(f"ทำเสียงไม่ได้ HTTP {r.status_code}: {r.text[:300]}")
    data = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    out.write_bytes(base64.b64decode(data))
    with wave.open(str(out), "rb") as w:
        return w.getnframes() / w.getframerate()
