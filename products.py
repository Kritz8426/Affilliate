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


def _read(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or []


def load_queue(path: Path) -> list[Product]:
    items = []
    for row in _read(path):
        for key in ("id", "name", "topic", "link", "image"):
            if not row.get(key):
                raise QueueError(f"สินค้า {row.get('id', '?')} ขาดช่อง {key}")
        image = path.parent / "images" / row["image"]
        if not row.get("used") and not image.is_file():
            raise QueueError(f"ไม่พบรูปสินค้า {row['image']} ใน queue/images")
        items.append(Product(str(row["id"]), row["name"], row["topic"], row["link"],
                             image, bool(row.get("used")), row.get("sources") or []))
    return items


def next_product(items: list[Product]) -> Product:
    for item in items:
        if not item.used:
            return item
    raise QueueError("ไม่มีสินค้าเหลือ กรุณาเติมคิวใน queue/products.yaml")


def mark_used(path: Path, product_id: str) -> None:
    rows = _read(path)
    for row in rows:
        if str(row["id"]) == product_id:
            row["used"] = True
    path.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False), encoding="utf-8")
