"""ภาพตัวอย่างโมเดลให้เจ้าของตรวจ: หน้า ข้าง เฉียง ซูม แยกชิ้น วางคู่รูปสินค้าจริง
ใช้: python -m src.preview <product_id>"""
import json
import subprocess
import sys
from pathlib import Path

from .graphics import render_scene
from .models import ModelError, center, load_model
from .products import load_queue


def preview(root: Path, product_id: str) -> Path:
    model = load_model(root, product_id)
    product = next((p for p in load_queue(root / "queue/products.yaml") if p.id == product_id), None)
    if not model or not product:
        raise ModelError(f"ไม่พบสินค้าหรือโมเดลที่ใช้ได้: {product_id}")
    out = root / "out/preview"
    views = [{"view": "whole", "angle": a} for a in (0, 90, 180, 35)]  # 180 = ด้านหลังที่ AI เดา ต้องตรวจ
    # ซูมชิ้นบนสุด ให้เห็นรายละเอียดเล็ก
    top = max(model["parts"], key=lambda p: center(p)[1:])
    views.append({"view": "focus", "part": top["id"], "angle": 0, "dim": 1})
    if any(any(p["explode"] or ()) for p in model["parts"]):
        views.append({"view": "explode", "angle": 25})
    shots = []
    for i, view in enumerate(views):
        frames = render_scene({"model": model, **view}, 1 / 30, out / f"{product_id}-{i}", root / "graphics")
        shots.append(frames / "00000.png")
    shots.append(product.images[0])
    inputs = [arg for s in shots for arg in ("-i", str(s))]
    scaled = "".join(f"[{i}:v]scale=-2:960,format=rgb24[v{i}];" for i in range(len(shots)))
    joined = "".join(f"[v{i}]" for i in range(len(shots)))
    target = out / f"{product_id}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex",
                    f"{scaled}{joined}hstack=inputs={len(shots)}", "-frames:v", "1", str(target)], check=True)
    _viewer(root, model, out / f"{product_id}.html")
    return target


def _viewer(root: Path, model: dict, target: Path) -> None:
    """scene.html + โมเดลนี้ เปิดในเบราว์เซอร์แล้วลากหมุนดูรอบตัวได้"""
    spec = json.dumps({"model": model, "view": "whole"}, ensure_ascii=False).replace("<", "\\u003c")
    page = (root / "graphics/scene.html").read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page.replace("<script>\n", f"<script>window.SPEC = {spec};</script>\n<script>\n", 1),
                      encoding="utf-8")


if __name__ == "__main__":
    print(preview(Path("."), sys.argv[1]))
