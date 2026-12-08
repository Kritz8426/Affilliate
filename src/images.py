"""ภาพฉากด้วย Cloudflare Workers AI"""
import base64
from pathlib import Path

import requests

from src import retry
from src.script import QuotaError

NO_TEXT = "no text, no letters, no logos"


def draw(prompt: str, out: Path, account_id: str, token: str, model: str) -> Path:
    r = retry.post(
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": f"{prompt[:1900]}, {NO_TEXT}", "steps": 4},
        timeout=120,
    )
    if r.status_code == 429:
        raise QuotaError("โควตาภาพ Cloudflare หมด")
    if not r.ok:
        raise RuntimeError(f"ทำภาพไม่ได้ HTTP {r.status_code}: {r.text[:300]}")
    out.write_bytes(base64.b64decode(r.json()["result"]["image"]))
    return out
