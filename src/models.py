"""โมเดลสินค้า 3 มิติ (models/<id>.json) เป็นข้อมูลล้วน AI ร่างได้ จึงต้องตรวจทุกช่องก่อนวาด"""
import json
import math
import re
from pathlib import Path

MAX_PARTS, MAX_ABS, MAX_COPIES = 60, 60, 400
FINISHES = ("metal", "plastic", "rubber", "glass", "matte")
SIZE_LENGTH = {"box": 3, "cylinder": 3, "sphere": 1, "torus": 2, "gear": 3, "repeat": 5, "ring": 4}


class ModelError(Exception):
    pass


def _need(ok, message):
    if not ok:
        raise ModelError(message)


def _numbers(value, length):
    return (isinstance(value, list) and len(value) == length and all(
        type(n) in (int, float) and math.isfinite(n) and abs(n) <= MAX_ABS for n in value))


def _area(points):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))) / 2


def center(part):
    """จุดกลางชิ้น (outline เก็บพิกัดจริงในเส้นขอบ position จึงเป็นแค่ระยะเลื่อน)"""
    x, y, z = part["position"]
    if part["shape"] == "outline":
        xs, ys = zip(*part["size"][1])
        x, y = x + (min(xs) + max(xs)) / 2, y + (min(ys) + max(ys)) / 2
    return x, y, z


def _check_size(shape, size):
    if shape == "lathe":
        return (isinstance(size, list) and 2 <= len(size) <= 30
                and all(_numbers(p, 2) and p[0] >= 0 for p in size) and any(p[0] > 0 for p in size))
    if shape == "outline":  # [หนา, [[x,y], ...]] เส้นขอบลากตามรูป ดันหนาตามแกน z
        return (isinstance(size, list) and len(size) == 2 and _numbers(size[:1], 1) and size[0] > 0
                and isinstance(size[1], list) and 3 <= len(size[1]) <= 80
                and all(_numbers(p, 2) for p in size[1]) and _area(size[1]) > 0)
    if shape == "tube":  # [รัศมี, [[x,y,z], ...]]
        return (isinstance(size, list) and len(size) == 2 and _numbers(size[:1], 1) and size[0] > 0
                and isinstance(size[1], list) and 2 <= len(size[1]) <= 60
                and all(_numbers(p, 3) for p in size[1]))
    if not (shape in SIZE_LENGTH and _numbers(size, SIZE_LENGTH[shape]) and all(n > 0 for n in size)):
        return False
    if shape == "gear":
        return type(size[2]) is int and 6 <= size[2] <= 60
    if shape == "repeat":
        return type(size[2]) is int and type(size[3]) is int and size[2] * size[3] <= MAX_COPIES
    if shape == "ring":
        return type(size[2]) is int and size[2] <= 60
    return True


def validate_model(model: dict) -> None:
    parts = model.get("parts") if isinstance(model, dict) else None
    _need(isinstance(parts, list) and 1 <= len(parts) <= MAX_PARTS, f"ต้องมีชิ้นส่วน 1-{MAX_PARTS} ชิ้น")
    tilt = model.get("tilt", 0)
    _need(type(tilt) in (int, float) and -30 <= tilt <= 30, "tilt ต้อง -30 ถึง 30")
    seen = set()
    for part in parts:
        _need(isinstance(part, dict), "ชิ้นส่วนต้องเป็น object")
        pid = part.get("id")
        _need(isinstance(pid, str) and re.fullmatch(r"[a-z0-9_]+", pid) and pid not in seen,
              f"id ผิดหรือซ้ำ: {pid}")
        seen.add(pid)
        name = part.get("name")
        _need(isinstance(name, str) and 1 <= len(name) <= 24, f"{pid}: name ต้องยาว 1-24 ตัวอักษร")
        _need(isinstance(part.get("shape"), str) and _check_size(part["shape"], part.get("size")),
              f"{pid}: shape/size ผิด")
        for key in ("position", "rotation", "explode"):
            limit = 360 if key == "rotation" else MAX_ABS
            value = part.get(key)
            if key == "explode" and value is None and key in part:
                continue  # ซ่อนตอนแยกชิ้น
            _need(isinstance(value, list) and len(value) == 3 and all(
                type(n) in (int, float) and math.isfinite(n) and abs(n) <= limit for n in value),
                f"{pid}: {key} ผิด")
        _need(re.fullmatch(r"#[0-9a-fA-F]{6}", str(part.get("color"))), f"{pid}: color ผิด")
        opacity = part.get("opacity")
        _need(type(opacity) in (int, float) and 0.1 <= opacity <= 1, f"{pid}: opacity ต้อง 0.1-1")
        _need(part.get("finish") in (None, *FINISHES), f"{pid}: finish ต้องเป็นหนึ่งใน {FINISHES}")
        _need(type(part.get("guessed", False)) is bool, f"{pid}: guessed ต้องเป็น true/false")
        source = part.get("source")
        _need(isinstance(source, str) and source.strip(), f"{pid}: ต้องระบุ source")
        motion = part.get("motion")
        _need(motion is None or (isinstance(motion, dict) and motion.get("type") in ("spin", "swing")
                                 and motion.get("axis") in ("x", "y", "z")), f"{pid}: motion ผิด")


def load_model(root: Path, product_id: str) -> dict | None:
    path = root / "models" / f"{product_id}.json"
    if not path.is_file():
        return None
    try:
        model = json.loads(path.read_text(encoding="utf-8"))
        validate_model(model)
    except (OSError, ValueError, ModelError) as exc:
        print(f"โมเดล {path.name} ใช้ไม่ได้: {exc}")
        return None
    return model


def is_approved(model: dict | None) -> bool:
    return bool(model) and model.get("approved") is True
