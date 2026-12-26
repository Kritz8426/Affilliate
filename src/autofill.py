"""ดึงชื่อ+รูปจาก 1 ลิงก์สินค้าที่คุณเลือกเองมาเติมคิวให้ (ไม่ไล่สแกนร้านค้า กันความเสี่ยง)"""
import re
import unicodedata
import uuid
from html import unescape
from pathlib import Path

import requests
import yaml

HEADERS = {"User-Agent": "Mozilla/5.0 (affiliate-clip link-preview)"}


def extract_meta(html: str) -> tuple[str, str | None]:
    def meta(prop):
        m = re.search(rf'<meta[^>]+property=["\']{prop}["\'][^>]+content=["\']([^"\']+)', html, re.I)
        return unescape(m.group(1)).strip() if m else None

    name = meta("og:title")
    if not name:
        m = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
        name = unescape(m.group(1)).strip() if m else None
    if not name:
        raise ValueError("หาชื่อสินค้าจากลิงก์นี้ไม่ได้ ใส่ชื่อเอง")
    return name, meta("og:image")


def _slug(name: str) -> str:
    ascii_only = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only.lower()).strip("-")
    return slug or uuid.uuid4().hex[:8]


def add_product(queue_root: Path, url: str, name: str | None = None) -> str:
    """ดึงหน้าลิงก์ 1 หน้า เติมสินค้าใหม่ในคิว คืนค่า id ที่ได้
    ดึงชื่อ/รูปไม่ได้ (เว็บกันบอท) ก็ยังเติมคิวได้ถ้าคุณพิมพ์ name มาเอง"""
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    image_url = None
    try:
        detected_name, image_url = extract_meta(r.text)
        name = name or detected_name
    except ValueError:
        if not name:
            raise ValueError("หาชื่อสินค้าจากลิงก์นี้ไม่ได้ (เว็บอาจกันบอท) กรุณาพิมพ์ชื่อสินค้าเอง")
        print("ดึงชื่อจากหน้าเว็บไม่ได้ ใช้ชื่อที่คุณพิมพ์มาแทน")
    product_id = _slug(name)
    filename = f"{product_id}.jpg"
    image_bytes = requests.get(image_url, headers=HEADERS, timeout=30).content if image_url else None
    if image_bytes:
        (queue_root / "images" / filename).write_bytes(image_bytes)

    queue_path = queue_root / "products.yaml"
    rows = yaml.safe_load(queue_path.read_text(encoding="utf-8")) or []
    rows.append({
        "id": product_id, "name": name, "topic": "แก้คำนี้ให้ตรงหมวดสินค้า",
        "link": url, "image": filename if image_bytes else "ใส่ชื่อไฟล์รูปเอง",
        "sources": [], "used": False,
    })
    queue_path.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return product_id
