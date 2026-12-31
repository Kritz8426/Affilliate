"""ทำคลิป 1 ตัวจากสินค้าถัดไปในคิว: python -m src.main"""

import os
import wave
from pathlib import Path

import yaml

from src.graphics import render_scene
from src.images import draw
from src.models import is_approved, load_model
from src.products import load_queue, mark_used, next_product  # noqa: F401 (ให้ error ข้อความเดิมตอนคิวว่าง)
from src.render import render
from src.script import write_script
from src.sources import find_sources
from src.trends import fetch_trends, rank
from src.tts import speak_many

GRAPHICS_DIR = Path(__file__).resolve().parent.parent / "graphics"


TIERS = {
    1: "ลิงก์ของเจ้าของ",
    2: "เว็บที่เชื่อถือได้",
    3: "Wikipedia (ตรวจให้ละเอียด)",
}

SECRETS = (
    "GEMINI_API_KEY",
    "CF_ACCOUNT_ID",
    "CF_API_TOKEN",
)


def run(root: Path) -> Path:
    queue = root / "queue" / "products.yaml"

    # ตรวจสอบคิวและรูปภาพ แล้วเลือกตัวที่ตรงกระแสที่สุด
    items = load_queue(queue)
    config = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    # ใช้เฉพาะสินค้าที่เจ้าของอนุมัติโมเดลแล้ว
    models_3d = {p.id: load_model(root, p.id) for p in items if not p.used}
    ready = [p for p in items if not p.used and is_approved(models_3d[p.id])]
    if models_3d and not ready:
        raise RuntimeError(f"ไม่มีสินค้าที่อนุมัติโมเดลแล้ว (รออนุมัติ: {', '.join(models_3d)})")
    product = rank(ready or items, fetch_trends(config.get("trends_url", "")))
    product_model = models_3d[product.id]

    # ตรวจสอบ Secrets
    missing = [
        name
        for name in SECRETS
        if not os.environ.get(name)
    ]

    if missing:
        raise RuntimeError(
            f"ยังไม่ได้ใส่ Secrets: {', '.join(missing)}"
        )

    key, account, token = (
        os.environ[name].strip()
        for name in SECRETS
    )

    out = root / "out"
    work = out / "work"

    work.mkdir(parents=True, exist_ok=True)

    print(f"สินค้า: {product.name}\n1/4 หาข้อมูล")

    docs = find_sources(
        product,
        key,
        config["text_model"],
        config["trusted_domains"],
    )

    print("2/4 เขียนบท")

    models = [config["text_model"]] + list(config.get("text_model_fallbacks") or [])
    script = write_script(
        product,
        docs,
        key,
        models,
        product_model,
    )

    print("3/4 ทำเสียง (คำขอเดียวทั้งคลิป กันโควตา TTS หมด)")

    audio = speak_many(
        [scene.text for scene in script.scenes],
        work,
        key,
        config["tts_model"],
        config["voice"],
    )

    print("3.5/4 ทำภาพ")

    images = []

    # เตรียมรูปสินค้าทั้งหมด
    product_images = product.images or [product.image]

    # ความยาวเสียงแต่ละฉาก (ฉากกราฟิกต้องเรนเดอร์ให้พอดีเป๊ะ ไม่งั้นภาพกับเสียงไม่ตรงกัน)
    seconds = []
    for path in audio:
        with wave.open(str(path), "rb") as w:
            seconds.append(w.getnframes() / w.getframerate())

    print(f"เสียง {sum(seconds):.0f} วินาที จาก {sum(len(s.text) for s in script.scenes)} ตัวอักษร")

    for i, scene in enumerate(script.scenes):
        if scene.graphic is not None:
            # กราฟิกเคลื่อนไหว (โมเดลสินค้า 3 มิติ / แผนภาพ) เรนเดอร์ด้วย Node+Three.js
            images.append(render_scene({"model": product_model, **scene.graphic}, seconds[i], work / f"{i}-frames", GRAPHICS_DIR))
        elif scene.image_prompt is None:
            # วนใช้รูปสินค้าตามลำดับ (ฉากสุดท้าย = รูปจริงเสมอ)
            images.append(product_images[i % len(product_images)])
        else:
            # เผื่อย้อนกลับ: บทรุ่นเก่าที่ยังสั่งภาพ AI แบบเดิมอยู่
            images.append(draw(scene.image_prompt, work / f"{i}.jpg", account, token, config["image_model"]))

    print("4/4 ตัดต่อ")

    render(
        images,
        audio,
        [scene.text for scene in script.scenes],
        out / "clip.mp4",
    )

    # บันทึกไฟล์ผลลัพธ์
    files = {
        "caption.txt": script.caption,

        "source.txt": "\n".join(
            f"{TIERS[doc.tier]}: {doc.url}"
            for doc in docs
        ),

        "link.txt": product.link,

        "script.txt": "\n".join(
            scene.text
            for scene in script.scenes
        ),
    }

    for name, content in files.items():
        (out / name).write_text(
            content + "\n",
            encoding="utf-8",
        )

    # ทำเครื่องหมายว่าใช้สินค้าแล้ว
    # หลังจากทุกขั้นตอนสำเร็จเท่านั้น
    mark_used(queue, product.id)

    return out


if __name__ == "__main__":
    run(Path.cwd())
