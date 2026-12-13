import math
import random
import struct
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

BASE = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video")
OUT = BASE / "out"
VERIFY = OUT / "verify_frames"
HTML_PATH = BASE / "src" / "shot2_v3_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000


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
        freq = 135 * math.exp(-t * 18) + 48
        body = math.sin(2 * math.pi * freq * t) * math.exp(-t * 14)
        slap = rng.uniform(-1, 1) * math.exp(-t * 55) * 0.45
        out.append(body * 0.85 + slap)
    return out


def gen_soft_tick(freq=1180):
    n = int(0.05 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 95)
        out.append(math.sin(2 * math.pi * freq * t) * env * 0.25)
    return out


def build_sfx_track(duration_sec, events, wav_path):
    buf = [0.0] * int(math.ceil(duration_sec * SR))
    cache = {
        "shutter": gen_shutter(),
        "whoosh": gen_whoosh(),
        "slash": gen_slash(),
        "check": gen_check_chime(),
        "pop": gen_key_pop(),
        "stamp": gen_stamp_thud(),
        "tick1": gen_soft_tick(1120),
        "tick2": gen_soft_tick(1260),
    }
    for t_sec, kind, gain in events:
        add_sfx(buf, t_sec, cache[kind], gain)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        clamped = [max(-0.95, min(0.95, s)) for s in buf]
        raw = struct.pack("<" + "h" * len(clamped), *[int(s * 32767) for s in clamped])
        wf.writeframes(raw)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)

    name = "EP01_Shot2_v3_9x16"
    dur = 8.0
    total_frames = int(round(dur * FPS))
    wav_path = OUT / f"{name}_sfx.wav"
    mp4_path = OUT / f"{name}.mp4"

    cfg = {
        "mode": "人像",
        "chapter": "饮食核心",
        "eyebrow": "KEY INSIGHT · 02",
        "texture": 4,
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
        "durationSeconds": dur,
        "subtitles": [
            {"start": 0.0, "end": 2.4, "html": '重点不是 <span class="hl">严格计算热量</span>'},
            {"start": 2.4, "end": 4.6, "html": '也不是天天 <span class="hl">硬啃水煮菜</span>'},
            {"start": 4.6, "end": 8.1, "html": '而是只要 <span class="hl">基本控制正餐</span>'},
        ],
    }

    sfx_events = [
        (0.02, "shutter", 0.55),
        (0.55, "whoosh", 0.35),
        (0.80, "tick1", 0.22),
        (1.08, "tick2", 0.22),
        (1.34, "tick1", 0.24),
        (1.56, "slash", 0.48),
        (2.55, "whoosh", 0.35),
        (3.56, "slash", 0.48),
        (4.75, "whoosh", 0.38),
        (5.65, "check", 0.58),
        (5.98, "pop", 0.42),
        (6.88, "stamp", 0.65),
    ]

    build_sfx_track(dur, sfx_events, wav_path)

    verify_times = [1.4, 3.1, 3.5, 5.4, 7.2]
    verify_idxs = {int(round(vt * FPS)): vt for vt in verify_times}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH.as_uri(), wait_until="load")
        page.evaluate("cfg => window.initShot(cfg)", cfg)
        page.wait_for_timeout(150)

        cmd = [
            FFMPEG, "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart",
            str(mp4_path),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        for f_idx in range(total_frames):
            t = f_idx / FPS
            page.evaluate("t => window.renderAt(t)", t)
            jpg_bytes = page.screenshot(type="jpeg", quality=95)
            proc.stdin.write(jpg_bytes)

            if f_idx in verify_idxs:
                vt = verify_idxs[f_idx]
                (VERIFY / f"{name}_t{vt:.1f}s.jpg").write_bytes(jpg_bytes)
            if (f_idx + 1) % 60 == 0 or f_idx == total_frames - 1:
                print(f"[{name}] {f_idx + 1}/{total_frames} frames", flush=True)

        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore")
        ret = proc.wait()
        browser.close()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed for {name}:\n{err}")

    if wav_path.exists():
        wav_path.unlink()
    print(f"Rendered {mp4_path} ({total_frames} frames, {dur}s)", flush=True)


if __name__ == "__main__":
    main()
