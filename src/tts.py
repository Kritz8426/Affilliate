"""เสียงพากย์ด้วย Gemini 3.8 TTS (ได้ไฟล์ WAV)"""
import base64
import wave
from pathlib import Path

import requests

from src import retry
from src.script import QuotaError


def speak_many(texts: list[str], out_dir: Path, api_key: str, model: str, voice: str) -> list[Path]:
    """พากย์ทุกฉากในคำขอเดียว (ประหยัดโควตา TTS ฟรีที่เหลือวันละไม่กี่ครั้ง)
    แล้วตัดเสียงรวมแบ่งตามสัดส่วนความยาวข้อความของแต่ละฉาก"""
    full = out_dir / "full.wav"
    speak("\n\n".join(texts), full, api_key, model, voice)
    total_chars = sum(len(t) for t in texts) or 1
    with wave.open(str(full), "rb") as w:
        params = w.getparams()
        frames = w.readframes(w.getnframes())
    frame_size = params.sampwidth * params.nchannels
    paths, start = [], 0
    for i, text in enumerate(texts):
        n_frames = round(params.nframes * len(text) / total_chars)
        end = params.nframes if i == len(texts) - 1 else start + n_frames
        chunk = out_dir / f"{i}.wav"
        with wave.open(str(chunk), "wb") as w:
            w.setparams(params)
            w.writeframes(frames[start * frame_size:end * frame_size])
        paths.append(chunk)
        start = end
    return paths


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
