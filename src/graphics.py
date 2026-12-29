"""สั่ง Node+Three.js เรนเดอร์ 1 ฉากกราฟิก (โมเดลสินค้า 3 มิติ หรือแผนภาพลำดับ) เป็นเฟรม PNG
ความยาวเฟรมต้องตรงกับเสียงพากย์ของฉากนั้นเป๊ะ (คุมด้วย duration ไม่ใช่เวลาจริงของเครื่อง)"""
import json
import subprocess
from pathlib import Path

FPS = 15  # Chrome วาดด้วย CPU ช้า 30 เฟรมทำให้ฉากยาวเกินเพดาน 180 วินาที
KEYS = {"view", "part", "steps", "label"}  # คีย์อื่นห้าม กันบทเขียนทับโมเดลตอนรวมเป็น spec
MAX_LABEL, MAX_STEP = 40, 20


class GraphicsError(Exception):
    pass


def views_for(model: dict) -> list[str]:
    explode = ["explode"] if any(any(p["explode"] or ()) for p in model["parts"]) else []
    return ["whole", "focus", *explode, "flow"]


def validate_spec(graphic: dict, model: dict) -> None:
    if not isinstance(graphic, dict) or set(graphic) - KEYS:
        raise GraphicsError(f"graphic ต้องมีเฉพาะคีย์ {sorted(KEYS)}")
    view = graphic.get("view")
    if view not in views_for(model):
        raise GraphicsError(f"view ต้องเป็นหนึ่งใน {views_for(model)}")
    label = graphic.get("label") or ""
    if not isinstance(label, str) or len(label) > MAX_LABEL:
        raise GraphicsError(f"label ต้องเป็นข้อความไม่เกิน {MAX_LABEL} ตัวอักษร")
    if view == "focus" and graphic.get("part") not in [p["id"] for p in model["parts"]]:
        raise GraphicsError(f"ไม่มีชิ้นส่วน {graphic.get('part')} ในโมเดล")
    if view == "flow":
        steps = graphic.get("steps")
        if not (isinstance(steps, list) and 2 <= len(steps) <= 4
                and all(isinstance(x, str) and 0 < len(x) <= MAX_STEP for x in steps)):
            raise GraphicsError(f"flow ต้องมี steps 2-4 ข้อ ข้อละไม่เกิน {MAX_STEP} ตัวอักษร")


def render_scene(spec: dict, duration: float, out_dir: Path, graphics_dir: Path, fps: int = FPS) -> Path:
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
