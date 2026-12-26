"""ทำคลิป 1 ตัวจากสินค้าถัดไปในคิว: python -m src.main"""

import os
from pathlib import Path

import yaml

from src.images import draw
from src.products import load_queue, mark_used, next_product  # noqa: F401 (ให้ error ข้อความเดิมตอนคิวว่าง)
from src.render import render
from src.script import write_script
from src.sources import find_sources
from src.trends import fetch_trends, rank
from src.tts import speak_many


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
    product = rank(items, fetch_trends(config.get("trends_url", "")))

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

    for i, scene in enumerate(script.scenes):
        # เลือกรูปภาพ
        if scene.image_prompt is None:

            # วนใช้รูปสินค้าตามลำดับ
            product_image = product_images[
                i % len(product_images)
            ]

            images.append(product_image)

        else:

            # สร้างภาพจาก Prompt
            generated_image = draw(
                scene.image_prompt,
                work / f"{i}.jpg",
                account,
                token,
                config["image_model"],
            )

            images.append(generated_image)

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
