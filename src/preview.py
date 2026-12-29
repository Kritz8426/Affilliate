"""ภาพตัวอย่างโมเดลให้เจ้าของตรวจ: หน้า ข้าง เฉียง ซูม แยกชิ้น วางคู่รูปสินค้าจริง
ใช้: python -m src.preview <product_id>"""
import subprocess
import sys
from pathlib import Path

from .graphics import render_scene
from .models import ModelError, load_model
from .products import load_queue


def preview(root: Path, product_id: str) -> Path:
    model = load_model(root, product_id)
    product = next((p for p in load_queue(root / "queue/products.yaml") if p.id == product_id), None)
    if not model or not product:
        raise ModelError(f"ไม่พบสินค้าหรือโมเดลที่ใช้ได้: {product_id}")
    out = root / "out/preview"
    views = [{"view": "whole", "angle": a} for a in (0, 90, 35)]
    # ซูมชิ้นบนสุด ให้เห็นรายละเอียดเล็ก
    top = max(model["parts"], key=lambda p: (p["position"][1], p["position"][2]))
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
    return target


if __name__ == "__main__":
    print(preview(Path("."), sys.argv[1]))
