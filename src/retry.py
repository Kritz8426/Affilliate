"""เรียกซ้ำเมื่อเซิร์ฟเวอร์ไม่ว่างหรือตอบช้าเกินเวลา (ไม่เรียกซ้ำเมื่อโควตาหมด)"""
import time

import requests

BUSY = {500, 502, 503, 504}
WAITS = (20, 60, 120)  # วินาที


def post(url, **kwargs):
    for wait in (*WAITS, None):
        try:
            r = requests.post(url, **kwargs)
            if r.status_code not in BUSY:
                return r
            print(f"เซิร์ฟเวอร์ไม่ว่าง (HTTP {r.status_code})")
        except (requests.Timeout, requests.ConnectionError) as exc:
            r, error = None, exc
            print(f"ต่อเซิร์ฟเวอร์ไม่ได้: {type(exc).__name__}")
        if wait is not None:
            print(f"รอ {wait} วินาที")
            time.sleep(wait)
    if r is None:
        raise error
    return r
