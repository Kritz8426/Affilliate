"""จัดลำดับคิวตามกระแส Google Trends (ไม่แตะหน้า Shopee/TikTok เลย กันความเสี่ยง)"""
import re
import xml.etree.ElementTree as ET

import requests

from src.products import Product, next_product


def fetch_trends(url: str) -> list[str]:
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        root = ET.fromstring(r.content)
        return [e.text for e in root.iter() if e.tag.endswith("}approx_traffic") is False
                and e.tag.endswith("title") and e.text]
    except (requests.RequestException, ET.ParseError):
        print("ดึง Google Trends ไม่ได้ ใช้ลำดับคิวเดิม")
        return []


def _norm(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def rank(items: list[Product], trend_terms: list[str]) -> Product:
    pending = [i for i in items if not i.used]
    if not pending:
        return next_product(items)  # ให้ error ข้อความเดิม เมื่อคิวว่าง
    trend_words = set()
    for term in trend_terms:
        trend_words |= _norm(term)
    for item in pending:
        if _norm(item.name) & trend_words or _norm(item.topic) & trend_words:
            return item
    return pending[0]
