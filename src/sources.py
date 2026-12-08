"""หาข้อความอ้างอิง: ลิงก์เจ้าของ > เว็บที่เชื่อถือได้ > Wikipedia"""
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests

from src import retry

HEADERS = {"User-Agent": "affiliate-clip/0.1"}
MAX_CHARS = 12000


class SourceError(Exception):
    pass


class QuotaError(Exception):
    pass


@dataclass
class Source:
    url: str
    text: str
    tier: int


def tier_of(url: str, trusted: list[str]) -> int | None:
    host = (urlparse(url).hostname or "").lower()

    def under(domain):
        return host == domain or host.endswith("." + domain)

    if under("wikipedia.org"):
        return 3
    return 2 if any(under(d) for d in trusted) else None


class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "noscript"}

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        self.depth += tag in self.SKIP

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth and data.strip():
            self.parts.append(data.strip())


def fetch_page(url: str) -> tuple[str, str] | None:
    """คืน (URL จริงหลัง redirect, ข้อความ) หรือ None ถ้าอ่านไม่ได้"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
    except requests.RequestException as exc:
        print(f"อ่านเว็บไม่ได้ {url}: {type(exc).__name__}")
        return None
    kind = r.headers.get("content-type", "")
    if not r.ok or "html" not in kind:
        print(f"อ่านเว็บไม่ได้ {url}: HTTP {r.status_code} {kind}")
        return None
    parser = _Text()
    # เว็บไม่บอก charset: ให้เดาจากเนื้อหา กันภาษาไทยเพี้ยน
    if "charset" not in r.headers["content-type"].lower():
        r.encoding = r.apparent_encoding
    parser.feed(r.text)
    text = " ".join(parser.parts)[:MAX_CHARS]
    if len(text) < 200:
        print(f"อ่านเว็บไม่ได้ {url}: ได้ตัวหนังสือแค่ {len(text)} ตัว")
        return None
    return r.url, text


def search_urls(topic: str, api_key: str, model: str) -> list[str]:
    r = retry.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": api_key},
        json={
            "contents": [{"parts": [{"text":
                f"ค้นประวัติความเป็นมาของ {topic} จากหน่วยงานรัฐ มหาวิทยาลัย พิพิธภัณฑ์ หรือ Britannica"}]}],
            "tools": [{"google_search": {}}],
        },
        timeout=90,
    )
    if r.status_code == 429:
        print(f"คำเตือน: โควตาค้นเว็บใช้ไม่ได้ จะใช้ Wikipedia แทน: {r.text[:300]}")
        return []
    if not r.ok:
        print(f"คำเตือน: ใช้ Google Search ไม่ได้ (HTTP {r.status_code})")
        return []
    candidates = r.json().get("candidates") or [{}]
    chunks = candidates[0].get("groundingMetadata", {}).get("groundingChunks", [])
    return [c["web"]["uri"] for c in chunks if c.get("web", {}).get("uri")]


def wiki_urls(topic: str) -> list[str]:
    for lang in ("th", "en"):
        r = requests.get(
            f"https://{lang}.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": topic, "limit": 1, "format": "json"},
            headers=HEADERS, timeout=30,
        )
        if r.ok and r.json()[3]:
            return r.json()[3]
    return []


def _read(urls, trusted, want):
    found = {}
    for url in urls:
        page = fetch_page(url)
        if page and tier_of(page[0], trusted) == want:
            found[page[0]] = Source(page[0], page[1], want)
    return list(found.values())[:3]


def find_sources(product, api_key: str, model: str, trusted: list[str]) -> list[Source]:
    own = [Source(p[0], p[1], 1) for p in map(fetch_page, product.sources) if p]
    print(f"อ่านลิงก์ในคิวได้ {len(own)}/{len(product.sources)}")
    if own:
        return own
    found = _read(search_urls(product.topic, api_key, model), trusted, 2)
    if not found:
        found = _read(wiki_urls(product.topic), trusted, 3)
    if not found:
        raise SourceError(f"ไม่พบแหล่งข้อมูลของ {product.topic} ใส่ลิงก์ในช่อง sources")
    return found
