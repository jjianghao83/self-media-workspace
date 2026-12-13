import json
import math
import os
import random
import struct
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

BASE = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video")
ASSETS = BASE / "assets"
CROPPED = ASSETS / "cropped"
AD_FRAMES_DIR = CROPPED / "ad_shot5_frames"
OUT = BASE / "out"
VERIFY = OUT / "verify_frames"
HTML_PATH = BASE / "src" / "viewfinder_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000


def ensure_dirs():
    CROPPED.mkdir(parents=True, exist_ok=True)
    AD_FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)


def prepare_media():
    # 1. Shot 2 cropped 21d (880x1176 = 2x of 440x588)
    shot2_img = CROPPED / "21d_shot2.jpg"
    subprocess.run([
        FFMPEG, "-y", "-i", str(ASSETS / "21df236ac188fd0b781247446c305ed1.jpg"),
        "-vf", "crop=960:1279:820:0,scale=880:1176",
        "-q:v", "2", "-frames:v", "1", "-update", "1", str(shot2_img)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 2. Shot 5 live frames from ad (00:12.05 -> 00:13.40, zero passersby, tight torso abs flex)
    for f in AD_FRAMES_DIR.glob("*.jpg"):
        f.unlink()
    subprocess.run([
        FFMPEG, "-y",
        "-ss", "12.05", "-t", "1.35",
        "-i", str(ASSETS / "ad09aa308a70e3ba81b5581d51b6c824.mp4"),
        "-vf", "crop=450:370:255:0,scale=780:640,fps=30",
        "-q:v", "2", str(AD_FRAMES_DIR / "frame_%03d.jpg")
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    ad_frames = sorted(AD_FRAMES_DIR.glob("frame_*.jpg"))
    print(f"Prepared 21d_shot2.jpg and {len(ad_frames)} live ad frames for Shot 5.")
    return shot2_img, ad_frames


# --- Clean procedural SFX synthesis (matches guide.json acoustic cues) ---
def add_sfx(buf, t_sec, samples, gain=1.0):
    start = int(t_sec * SR)
    n = len(buf)
    for i, s in enumerate(samples):
        idx = start + i
        if 0 <= idx < n:
            buf[idx] += s * gain


def gen_shutter():
    rng = random.Random(42)
    dur = 0.14
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        # Two crisp mechanical clicks (blade open + mirror return)
        env1 = math.exp(-t * 90)
        env2 = math.exp(-max(0.0, t - 0.045) * 110) if t >= 0.045 else 0.0
        noise = rng.uniform(-1, 1)
        tone = math.sin(2 * math.pi * 1650 * t) * 0.35 + math.sin(2 * math.pi * 420 * t) * 0.45
        out.append((noise * 0.65 + tone * 0.35) * (env1 + 0.7 * env2))
    return out


def gen_whoosh(dur=0.22, freq_start=260, freq_end=980):
    rng = random.Random(101)
    n = int(dur * SR)
    out = []
    lp = 0.0
    for i in range(n):
        u = i / n
        env = math.sin(math.pi * u) ** 1.6
        raw = rng.uniform(-1, 1)
        # simple one-pole sweep filter
        alpha = 0.04 + 0.22 * u
        lp = lp + alpha * (raw - lp)
        tone = math.sin(2 * math.pi * (freq_start + (freq_end - freq_start) * u) * (i / SR)) * 0.12
        out.append((lp * 1.4 + tone) * env)
    return out


def gen_slash():
    rng = random.Random(77)
    dur = 0.20
    n = int(dur * SR)
    out = []
    prev = 0.0
    for i in range(n):
        u = i / n
        t = i / SR
        env = math.sin(math.pi * u) * math.exp(-u * 2.2)
        raw = rng.uniform(-1, 1)
        hp = raw - 0.78 * prev
        prev = raw
        sweep = math.sin(2 * math.pi * (920 - 520 * u) * t) * 0.32
        out.append((hp * 0.55 + sweep) * env)
    return out


def gen_check_chime():
    dur = 0.34
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        # Bright two-note upward harmonic check (A5 -> E6)
        env1 = math.exp(-t * 14)
        env2 = math.exp(-max(0.0, t - 0.065) * 11) if t >= 0.065 else 0.0
        s1 = math.sin(2 * math.pi * 880 * t) * env1 * 0.55
        s2 = (math.sin(2 * math.pi * 1318.5 * t) + 0.35 * math.sin(2 * math.pi * 2637 * t)) * env2 * 0.55
        out.append(s1 + s2)
    return out


def gen_key_pop():
    dur = 0.26
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 15)
        f = 520 + 220 * math.exp(-t * 35)
        s = math.sin(2 * math.pi * f * t) * 0.6 + math.sin(2 * math.pi * 1046.5 * t) * 0.28
        out.append(s * env)
    return out


def gen_stamp_thud():
    rng = random.Random(303)
    dur = 0.26
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        # Low punchy rubber stamp impact + paper slap
        freq = 135 * math.exp(-t * 18) + 48
        body = math.sin(2 * math.pi * freq * t) * math.exp(-t * 14)
        slap = rng.uniform(-1, 1) * math.exp(-t * 55) * 0.45
        out.append(body * 0.85 + slap)
    return out


def write_wav(path, samples):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        clamped = [max(-0.95, min(0.95, s)) for s in samples]
        raw = struct.pack("<" + "h" * len(clamped), *[int(s * 32767) for s in clamped])
        wf.writeframes(raw)


def build_sfx_track(duration_sec, events, wav_path):
    buf = [0.0] * int(math.ceil(duration_sec * SR))
    cache = {
        "shutter": gen_shutter(),
        "whoosh": gen_whoosh(),
        "slash": gen_slash(),
        "check": gen_check_chime(),
        "pop": gen_key_pop(),
        "stamp": gen_stamp_thud(),
    }
    for t_sec, kind, gain in events:
        add_sfx(buf, t_sec, cache[kind], gain)
    write_wav(wav_path, buf)


def render_shot(page, name, cfg, frame_srcs, sfx_events, verify_times):
    dur = cfg["durationSeconds"]
    total_frames = int(round(dur * FPS))
    wav_path = OUT / f"{name}_sfx.wav"
    mp4_path = OUT / f"{name}.mp4"

    build_sfx_track(dur, sfx_events, wav_path)

    page.goto(HTML_PATH.as_uri(), wait_until="load")
    page.evaluate("([cfg, srcs]) => window.initShot(cfg, srcs)", [cfg, frame_srcs])
    page.wait_for_timeout(150)

    # Start FFmpeg pipe accepting high-quality MJPEG frames (4x faster than PNG) + WAV SFX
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

    verify_frame_idxs = {int(round(vt * FPS)): vt for vt in verify_times}

    for f_idx in range(total_frames):
        t = f_idx / FPS
        page.evaluate("t => window.renderAt(t)", t)
        jpg_bytes = page.screenshot(type="jpeg", quality=95)
        proc.stdin.write(jpg_bytes)

        if f_idx in verify_frame_idxs:
            vt = verify_frame_idxs[f_idx]
            (VERIFY / f"{name}_t{vt:.1f}s.jpg").write_bytes(jpg_bytes)
        if (f_idx + 1) % 60 == 0 or f_idx == total_frames - 1:
            print(f"[{name}] {f_idx + 1}/{total_frames} frames", flush=True)

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed for {name}:\n{err}")

    if wav_path.exists():
        wav_path.unlink()
    print(f"Rendered {mp4_path} ({total_frames} frames, {dur}s)", flush=True)
    return mp4_path


def main():
    ensure_dirs()

    shot2_cfg = {
        "mode": "人像",
        "chapter": "饮食核心",
        "eyebrow": "KEY INSIGHT · 02",
        "layout": 2,
        "texture": 4,
        "goldStage": False,
        "pureBlack": True,
        "staticImage": "",
        "title": "重点不是苦行，而是",
        "titleKey": "基本控制正餐",
        "stamp": "核心",
        "items": [
            {"text": "严格计算热量", "mark": 1, "at": 0.6, "markAt": 1.6},
            {"text": "硬啃水煮菜", "mark": 1, "at": 2.6, "markAt": 3.6},
            {"text": "基本控制正餐", "mark": 2, "at": 4.8, "markAt": 5.7},
        ],
        "titleAt": 5.2,
        "keyAt": 6.0,
        "stampAt": 6.8,
        "recStart": 11,
        "durationSeconds": 8.0,
        "showCta": False,
        "subtitles": [
            {"start": 0.0, "end": 2.4, "html": '重点不是 <span class="hl">严格计算热量</span>'},
            {"start": 2.4, "end": 4.6, "html": '也不是天天 <span class="hl">硬啃水煮菜</span>'},
            {"start": 4.6, "end": 8.1, "html": '而是只要 <span class="hl">基本控制正餐</span>'},
        ],
    }

    shot5_cfg = {
        "mode": "自拍",
        "chapter": "下期预告",
        "eyebrow": "NEXT EPISODE · 05",
        "layout": 1,
        "texture": 1,
        "goldStage": False,
        "pureBlack": True,
        "staticImage": "",
        "title": "下期：六练降两练",
        "titleKey": "为何不掉肌",
        "stamp": "报身高",
        "items": [],
        "titleAt": 1.6,
        "keyAt": 3.1,
        "stampAt": 4.5,
        "recStart": 32,
        "durationSeconds": 7.0,
        "showCta": True,
        "subtitles": [
            {"start": 0.0, "end": 2.1, "html": '评论区留下你的 <span class="hl">身高体重</span>'},
            {"start": 2.1, "end": 4.4, "html": '关注进合集，下期讲 <span class="hl">六练降两练</span>'},
            {"start": 4.4, "end": 7.1, "html": '肌肉为什么 <span class="hl">没有掉</span>'},
        ],
    }

    shot2_sfx = [
        (0.02, "shutter", 0.55),
        (0.55, "whoosh", 0.35),
        (1.56, "slash", 0.48),
        (2.55, "whoosh", 0.35),
        (3.56, "slash", 0.48),
        (4.75, "whoosh", 0.38),
        (5.65, "check", 0.58),
        (5.98, "pop", 0.42),
        (6.88, "stamp", 0.65),
    ]

    shot5_sfx = [
        (0.02, "shutter", 0.55),
        (1.56, "whoosh", 0.38),
        (3.08, "pop", 0.52),
        (4.58, "stamp", 0.68),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)

        render_shot(
            page,
            "EP01_Shot2_v2_9x16",
            shot2_cfg,
            [],
            shot2_sfx,
            [3.9, 7.5],
        )

        render_shot(
            page,
            "EP01_Shot5_v2_9x16",
            shot5_cfg,
            [],
            shot5_sfx,
            [5.2],
        )

        browser.close()

    print("Done rendering separate v2 MP4s.", flush=True)


if __name__ == "__main__":
    main()
