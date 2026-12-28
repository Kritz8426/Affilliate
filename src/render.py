"""ตัดต่อคลิปจอตั้ง พร้อมซับไทย ด้วย FFmpeg"""
import subprocess
import tempfile
import wave
from pathlib import Path

from src.graphics import FPS

MIN_SECONDS, MAX_SECONDS = 30, 60
FONT = "Noto Sans Thai"

ASS_HEAD = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{FONT},64,&H00FFFFFF,&H00000000,1,5,0,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Text
"""


def _tokens(text: str) -> list[str]:
    from pythainlp.tokenize import word_tokenize

    return word_tokenize(text, engine="newmm", keep_whitespace=True)


def wrap_thai(text: str, width: int = 24) -> list[str]:
    lines, line = [], ""
    for word in _tokens(text):
        if line and len(line) + len(word) > width:
            lines.append(line)
            line = ""
        line += word
        while len(line) > width:  # คำเดียวยาวเกินบรรทัด
            lines.append(line[:width])
            line = line[width:]
    if line:
        lines.append(line)
    return lines


def check_duration(seconds: list[float]) -> None:
    total = sum(seconds)
    if not MIN_SECONDS <= total <= MAX_SECONDS:
        raise ValueError(f"เสียงรวม {total:.0f} วินาที ต้องอยู่ระหว่าง {MIN_SECONDS}-{MAX_SECONDS}")


def _stamp(t: float) -> str:
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def _subtitles(text: str, seconds: float) -> str:
    lines = wrap_thai(text.translate(str.maketrans("{}\\\n", "    ")))
    groups = [lines[i:i + 2] for i in range(0, len(lines), 2)]
    total = sum(len("".join(g)) for g in groups) or 1
    start, events = 0.0, []
    for group in groups:
        end = start + seconds * len("".join(group)) / total
        body = "\\N".join(x.strip() for x in group)
        events.append(f"Dialogue: 0,{_stamp(start)},{_stamp(end)},Sub,{body}\n")
        start = end
    return ASS_HEAD + "".join(events)


def _ffmpeg(args: list, cwd: str) -> None:
    done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args],
                          cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"FFmpeg ล้มเหลว: {done.stderr[-800:]}")


def render(images: list[Path], audio: list[Path], texts: list[str], out: Path) -> Path:
    if not len(images) == len(audio) == len(texts):
        raise ValueError("จำนวนภาพ เสียง และข้อความไม่เท่ากัน")
    seconds = []
    for path in audio:
        with wave.open(str(path), "rb") as w:
            seconds.append(w.getnframes() / w.getframerate())
    check_duration(seconds)
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, (image, sound, text, length) in enumerate(zip(images, audio, texts, seconds)):
            (Path(tmp) / f"{i}.ass").write_text(_subtitles(text, length), encoding="utf-8")
            if image.is_dir():  # ฉากกราฟิก: โฟลเดอร์เฟรม PNG ที่ Three.js เรนเดอร์มาแล้ว (1080x1920 อยู่แล้ว)
                graph = f"[0:v]setsar=1,ass={i}.ass,format=yuv420p[v]"
                in_args = ["-framerate", str(FPS), "-i", str((image / "%05d.png").resolve())]
            else:  # ฉากรูปนิ่ง: วางกลางจอ ไม่ครอป ไม่ยืด พื้นหลังเป็นภาพเดียวกันแบบเบลอ
                graph = (
                    "[0:v]split[a][b];"
                    "[a]scale=1080:1920:force_original_aspect_ratio=increase,"
                    "crop=1080:1920,boxblur=30:2[bg];"
                    "[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
                    f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,ass={i}.ass,format=yuv420p[v]"
                )
                in_args = ["-loop", "1", "-framerate", "30", "-i", str(image.resolve())]
            _ffmpeg([*in_args, "-i", str(sound.resolve()), "-filter_complex", graph,
                     "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-r", "30",
                     "-c:a", "aac", "-ar", "48000", "-t", f"{length:.3f}", f"{i}.mp4"], tmp)
            parts.append(f"file '{i}.mp4'\n")
        (Path(tmp) / "list.txt").write_text("".join(parts))
        _ffmpeg(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy",
                 str(out.resolve())], tmp)
    return out
