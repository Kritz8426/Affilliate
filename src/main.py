
"""ทำคลิป 1 ตัวจากสินค้าถัดไปในคิว: python -m src.main"""

import os
from pathlib import Path

import yaml

from src.images import draw
from src.products import load_queue, mark_used, next_product
from src.render import render
from src.script import write_script
from src.sources import find_sources
from src.tts import speak


TIERS = {
    1: "ลิงก์ของเจ้าของ",
    2: "เว็บที่เชื่อถือได้",
    3: "Wikipedia (ตรวจให้ละเอียด)"
}

SECRETS = (
    "GEMINI_API_KEY",
    "CF_ACCOUNT_ID",
    "CF_API_TOKEN"
)


def run(root: Path) -> Path:
    queue = root / "queue" / "products.yaml"

    # ตรวจสอบคิวและรูปภาพก่อนเรียก API
    product = next_product(load_queue(queue))

    missing = [
        name for name in SECRETS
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

    config = yaml.safe_load(
        (root / "config.yaml").read_text(encoding="utf-8")
    )

    out = root / "out"
    work = out / "work"

    work.mkdir(parents=True, exist_ok=True)

    print(f"สินค้า: {product.name}\n1/4 หาข้อมูล")

    docs = find_sources(
        product,
        key,
        config["text_model"],
        config["trusted_domains"]
    )

    print("2/4 เขียนบท")

    script = write_script(
        product,
        docs,
        key,
        config["text_model"]
    )

    print("3/4 ทำเสียงและภาพ")

    images = []
    audio = []

    # รองรับรูปสินค้าหลายรูป
    product_images = product.images or [product.image]

    for i, scene in enumerate(script.scenes):
        sound = work / f"{i}.wav"

        speak(
            scene.text,
            sound,
            key,
            config["tts_model"],
            config["voice"]
        )

        audio.append(sound)

        if scene.image_prompt is None:
            # วนใช้รูปสินค้าตามลำดับฉาก
            product_image = product_images[
                i % len(product_images)
            ]

            images.append(product_image)

        else:
            images.append(
                draw(
                    scene.image_prompt,
                    work / f"{i}.jpg",
                    account,
                    token,
                    config["image_model"]
                )
            )

    print("4/4 ตัดต่อ")

    render(
        images,
        audio,
        [s.text for s in script.scenes],
        out / "clip.mp4"
    )

    files = {
        "caption.txt": script.caption,
        "source.txt": "\n".join(
            f"{TIERS[d.tier]}: {d.url}"
            for d in docs
        ),
        "link.txt": product.link,
        "script.txt": "\n".join(
            s.text for s in script.scenes
        ),
    }

    for name, text in files.items():
        (out / name).write_text(
            text + "\n",
            encoding="utf-8"
        )

    # ทำเครื่องหมายว่าใช้สินค้าแล้วหลังทุกอย่างสำเร็จ
    mark_used(queue, product.id)

    return out


if __name__ == "__main__":
    run(Path.cwd())
