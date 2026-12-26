"""สั่ง Node+Three.js เรนเดอร์ 1 ฉากกราฟิก (ลูกศร/กล่องคำ/รูปทรง 3 มิติ) เป็นเฟรม PNG
ความยาวเฟรมต้องตรงกับเสียงพากย์ของฉากนั้นเป๊ะ (คุมด้วย duration ไม่ใช่เวลาจริงของเครื่อง)"""
import json
import subprocess
from pathlib import Path

SHAPES = {"gear", "box", "ball", "ring"}
ARROWS = {"right", "left", "up", "down", None}
MAX_LABEL = 40


class GraphicsError(Exception):
    pass


def validate_spec(spec: dict) -> None:
    if spec.get("shape") not in SHAPES:
        raise GraphicsError(f"shape ต้องเป็นหนึ่งใน {SHAPES}")
    if spec.get("arrow") not in ARROWS:
        raise GraphicsError(f"arrow ต้องเป็นหนึ่งใน {ARROWS}")
    label = spec.get("label", "")
    if len(label) > MAX_LABEL:
        raise GraphicsError(f"label ยาวเกิน {MAX_LABEL} ตัวอักษร")


def render_scene(spec: dict, duration: float, out_dir: Path, graphics_dir: Path, fps: int = 30) -> Path:
    validate_spec(spec)
    out_dir.mkdir(parents=True, exist_ok=True)
    spec_file = out_dir / "spec.json"
    spec_file.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(
        ["node", str(graphics_dir / "render_scene.mjs"), str(spec_file), str(out_dir),
         str(duration), str(fps)],
        capture_output=True, text=True, timeout=180,
    )
    if done.returncode:
        raise GraphicsError(f"เรนเดอร์กราฟิกไม่สำเร็จ: {done.stderr[-800:]}")
    return out_dir
