"""เรียกซ้ำเมื่อเซิร์ฟเวอร์ไม่ว่างชั่วคราว (ไม่เรียกซ้ำเมื่อโควตาหมด)"""
import time

import requests

BUSY = {500, 502, 503, 504}
WAITS = (20, 60, 120)  # วินาที


def post(url, **kwargs):
    r = requests.post(url, **kwargs)
    for wait in WAITS:
        if r.status_code not in BUSY:
            break
        print(f"เซิร์ฟเวอร์ไม่ว่าง (HTTP {r.status_code}) รอ {wait} วินาที")
        time.sleep(wait)
        r = requests.post(url, **kwargs)
    return r
