
from dataclasses import dataclass
from pathlib import Path

import yaml


class QueueError(Exception):
    pass


@dataclass
class Product:
    id: str
    name: str
    topic: str
    link: str
    image: Path
    used: bool
    sources: list[str]
    images: list[Path] | None = None

    def __post_init__(self) -> None:
        # รองรับโค้ดเดิมที่สร้าง Product โดยส่ง image เพียงรูปเดียว
        if self.images is None:
            self.images = [self.image]
        elif not self.images:
            self.images = [self.image]


def _read(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or []


def load_queue(path: Path) -> list[Product]:
    items = []

    for row in _read(path):
        for key in ("id", "name", "topic", "link", "image"):
            if not row.get(key):
                raise QueueError(
                    f"สินค้า {row.get('id', '?')} ขาดช่อง {key}"
                )

        raw_images = row["image"]

        # รองรับทั้ง String และ List
        if isinstance(raw_images, str):
            filenames = [raw_images]

        elif isinstance(raw_images, list):
            filenames = raw_images

        else:
            raise QueueError(
                f"สินค้า {row.get('id', '?')} "
                "ช่อง image ต้องเป็นชื่อไฟล์หรือรายการชื่อไฟล์"
            )

        # ตรวจสอบรายการรูปภาพ
        if not filenames or any(
            not isinstance(filename, str) or not filename.strip()
            for filename in filenames
        ):
            raise QueueError(
                f"สินค้า {row.get('id', '?')} "
                "ต้องระบุชื่อไฟล์ใน image อย่างน้อย 1 รูป"
            )

        # สร้าง Path ของรูปภาพทั้งหมด
        images = [
            path.parent / "images" / filename.strip()
            for filename in filenames
        ]

        # ตรวจสอบว่ารูปภาพมีอยู่จริง
        if not row.get("used"):
            missing_images = [
                image.name
                for image in images
                if not image.is_file()
            ]

            if missing_images:
                raise QueueError(
                    f"ไม่พบรูปสินค้า {', '.join(missing_images)} "
                    "ใน queue/images"
                )

        # สร้าง Product โดยรักษา image เดิมไว้
        items.append(
            Product(
                id=str(row["id"]),
                name=row["name"],
                topic=row["topic"],
                link=row["link"],
                image=images[0],
                used=bool(row.get("used")),
                sources=row.get("sources") or [],
                images=images,
            )
        )

    return items


def next_product(items: list[Product]) -> Product:
    for item in items:
        if not item.used:
            return item

    raise QueueError(
        "ไม่มีสินค้าเหลือ กรุณาเติมคิวใน queue/products.yaml"
    )


def mark_used(path: Path, product_id: str) -> None:
    rows = _read(path)

    for row in rows:
        if str(row["id"]) == product_id:
            row["used"] = True

    path.write_text(
        yaml.safe_dump(
            rows,
            allow_unicode=True,
            sort_keys=False
        ),
        encoding="utf-8"
    )
