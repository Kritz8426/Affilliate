import subprocess
import wave

import pytest

from src.graphics import FPS
from src.render import check_duration, render, wrap_thai


def test_wrap_keeps_words():
    text = "ใครอยากได้กดที่ตะกร้า" * 3
    lines = wrap_thai(text, 24)
    assert "".join(lines) == text and all(len(x) <= 24 for x in lines)


@pytest.mark.parametrize("seconds", [[10, 10], [31, 31]])
def test_duration_limits(seconds):
    with pytest.raises(ValueError):
        check_duration(seconds)


def test_render_makes_video(tmp_path):
    image = tmp_path / "a.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=640x640",
                    "-frames:v", "1", str(image)], check=True)
    sound = tmp_path / "a.wav"
    with wave.open(str(sound), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\0\0" * 24000 * 31)
    out = render([image], [sound], ["ใครอยากได้กดที่ตะกร้า"], tmp_path / "clip.mp4")
    assert out.stat().st_size > 10000


def test_render_frame_folder_keeps_length(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=s=1080x1920:r={FPS}",
                    "-frames:v", str(31 * FPS), str(frames / "%05d.png")], check=True)
    sound = tmp_path / "a.wav"
    with wave.open(str(sound), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\0\0" * 24000 * 31)
    out = render([frames], [sound], ["ใครอยากได้กดที่ตะกร้า"], tmp_path / "clip.mp4")
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                           "stream=r_frame_rate,duration", "-of", "csv=p=0", str(out)],
                          capture_output=True, text=True, check=True).stdout.strip().split(",")
    assert info[0] == "30/1" and abs(float(info[1]) - 31) < 0.2
