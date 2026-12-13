import math
import random
import struct
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

BASE = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video")
SRC_VIDEO = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\.user_uploaded\media_1795762273394_74b291a2.mp4")
FRAMES_DIR = BASE / "assets" / "cropped" / "shot1_user_frames"
OUT = BASE / "out"
VERIFY = OUT / "verify_frames"
HTML_PATH = BASE / "src" / "shot1_player_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000


def extract_user_frames():
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)

    for f in FRAMES_DIR.glob("*.jpg"):
        f.unlink()

    # Exact non-black 9:16 crop (396:704 at x=432, y=0) -> 576x1024 Lanczos
    subprocess.run([
        FFMPEG, "-y",
        "-i", str(SRC_VIDEO),
        "-vf", "crop=396:704:432:0,scale=576:1024:flags=lanczos,fps=30",
        "-q:v", "2",
        str(FRAMES_DIR / "frame_%04d.jpg")
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    frames = sorted(FRAMES_DIR.glob("frame_*.jpg"))
    print(f"Extracted {len(frames)} crisp 9:16 frames from user proof video.", flush=True)
    return frames


def add_sfx(buf, t_sec, samples, gain=1.0):
    start = int(t_sec * SR)
    n = len(buf)
    for i, s in enumerate(samples):
        idx = start + i
        if 0 <= idx < n:
            buf[idx] += s * gain


def gen_shutter():
    rng = random.Random(42)
    n = int(0.14 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env1 = math.exp(-t * 90)
        env2 = math.exp(-max(0.0, t - 0.045) * 110) if t >= 0.045 else 0.0
        noise = rng.uniform(-1, 1)
        tone = math.sin(2 * math.pi * 1650 * t) * 0.35 + math.sin(2 * math.pi * 420 * t) * 0.45
        out.append((noise * 0.65 + tone * 0.35) * (env1 + 0.7 * env2))
    return out


def gen_soft_pop():
    n = int(0.18 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 22)
        f = 340 + 260 * math.exp(-t * 32)
        out.append(math.sin(2 * math.pi * f * t) * env * 0.6)
    return out


def gen_mouse_click():
    rng = random.Random(88)
    n = int(0.16 * SR)
    out = []
    for i in range(n):
        t = i / SR
        # Tactile mouse click transient + subtle warm activation ping
        click = (rng.uniform(-1, 1) * 0.55 + math.sin(2 * math.pi * 2400 * t) * 0.45) * math.exp(-t * 140)
        ping = math.sin(2 * math.pi * 987.8 * t) * math.exp(-max(0.0, t - 0.015) * 20) * 0.38 if t >= 0.015 else 0.0
        out.append(click * 0.9 + ping)
    return out


def build_sfx(dur, wav_path):
    buf = [0.0] * int(math.ceil(dur * SR))
    add_sfx(buf, 0.02, gen_shutter(), 0.55)
    add_sfx(buf, 0.16, gen_soft_pop(), 0.32)
    add_sfx(buf, 0.70, gen_mouse_click(), 0.70)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        clamped = [max(-0.95, min(0.95, s)) for s in buf]
        wf.writeframes(struct.pack("<" + "h" * len(clamped), *[int(s * 32767) for s in clamped]))


def main():
    frames = extract_user_frames()
    dur = 7.0
    total_frames = int(round(dur * FPS))
    wav_path = OUT / "EP01_Shot1_v2_9x16_sfx.wav"
    mp4_path = OUT / "EP01_Shot1_v2_9x16.mp4"

    build_sfx(dur, wav_path)

    cfg = {
        "durationSeconds": dur,
        "recStart": 4,
        "clickAt": 0.70,
        "playStart": 0.76,
        "playDuration": 5.74,
        "subtitles": [
            {"start": 0.0, "end": 1.6, "html": '开头 <span class="hl">展示教资</span>'},
            {"start": 1.6, "end": 4.5, "html": '如果你也偏瘦想练成 <span class="hl">薄肌</span>'},
            {"start": 4.5, "end": 7.1, "html": '下面听我讲 <span class="hl">该怎么吃</span>'},
        ],
    }

    verify_times = [1.0, 3.0, 5.8]
    verify_idxs = {int(round(vt * FPS)): vt for vt in verify_times}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH.as_uri(), wait_until="load")
        page.evaluate("([cfg, srcs]) => window.initShot1(cfg, srcs)", [cfg, [f.as_uri() for f in frames]])
        page.wait_for_timeout(150)

        cmd = [
            FFMPEG, "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart",
            str(mp4_path)
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        for idx in range(total_frames):
            t = idx / FPS
            page.evaluate("t => window.renderAt(t)", t)
            jpg = page.screenshot(type="jpeg", quality=95)
            proc.stdin.write(jpg)
            if idx in verify_idxs:
                vt = verify_idxs[idx]
                (VERIFY / f"EP01_Shot1_v2_9x16_t{vt:.1f}s.jpg").write_bytes(jpg)
            if (idx + 1) % 60 == 0 or idx == total_frames - 1:
                print(f"[EP01_Shot1_9x16] {idx + 1}/{total_frames} frames", flush=True)

        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore")
        ret = proc.wait()
        browser.close()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed:\n{err}")

    if wav_path.exists():
        wav_path.unlink()
    print(f"Rendered {mp4_path} ({total_frames} frames, {dur}s)", flush=True)


if __name__ == "__main__":
    main()
