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
HTML_PATH = BASE / "src" / "shot5_triple_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000


def ensure_dirs():
    OUT.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)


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


def gen_card_in():
    n = int(0.14 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 28)
        f = 280 + 240 * math.exp(-t * 36)
        out.append(math.sin(2 * math.pi * f * t) * env * 0.55)
    return out


def gen_bar_ping():
    n = int(0.24 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 16)
        s = (
            math.sin(2 * math.pi * 1046.5 * t) * 0.55
            + math.sin(2 * math.pi * 1567.98 * t) * 0.30
        )
        out.append(s * env)
    return out


def gen_like_pop():
    rng = random.Random(205)
    n = int(0.28 * SR)
    out = []
    for i in range(n):
        t = i / SR
        # Tactile tap click + juicy bubble pop + C6 shimmer
        click = (rng.uniform(-1, 1) * 0.4 + math.sin(2 * math.pi * 2100 * t) * 0.6) * math.exp(-t * 130)
        pop_f = 460 + 480 * (1 - math.exp(-t * 45))
        pop = math.sin(2 * math.pi * pop_f * t) * math.exp(-t * 22) * 0.52
        chime = math.sin(2 * math.pi * 1046.5 * t) * math.exp(-max(0.0, t - 0.02) * 14) * 0.38 if t >= 0.02 else 0.0
        out.append(click * 0.65 + pop + chime)
    return out


def gen_collect_chime():
    rng = random.Random(206)
    n = int(0.32 * SR)
    out = []
    for i in range(n):
        t = i / SR
        click = (rng.uniform(-1, 1) * 0.35 + math.sin(2 * math.pi * 2400 * t) * 0.65) * math.exp(-t * 135)
        e5 = math.sin(2 * math.pi * 659.25 * t) * math.exp(-t * 15) * 0.36
        e6 = math.sin(2 * math.pi * 1318.51 * t) * math.exp(-max(0.0, t - 0.02) * 12) * 0.45 if t >= 0.02 else 0.0
        shimmer = math.sin(2 * math.pi * 2637.02 * t) * math.exp(-max(0.0, t - 0.03) * 16) * 0.18 if t >= 0.03 else 0.0
        out.append(click * 0.55 + e5 + e6 + shimmer)
    return out


def gen_follow_lock():
    rng = random.Random(207)
    n = int(0.42 * SR)
    out = []
    for i in range(n):
        t = i / SR
        click = (rng.uniform(-1, 1) * 0.45 + math.sin(2 * math.pi * 2200 * t) * 0.55) * math.exp(-t * 140)
        # Rising G5 -> C6 -> G6 triumph lock
        n1 = math.sin(2 * math.pi * 783.99 * t) * math.exp(-t * 16) * 0.42
        n2 = (
            (math.sin(2 * math.pi * 1046.5 * t) * 0.48 + math.sin(2 * math.pi * 1567.98 * t) * 0.32)
            * math.exp(-max(0.0, t - 0.055) * 10)
            if t >= 0.055
            else 0.0
        )
        out.append(click * 0.6 + n1 + n2)
    return out


def gen_key_pop():
    n = int(0.32 * SR)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 13)
        f = 520 + 240 * math.exp(-t * 34)
        s = (
            math.sin(2 * math.pi * f * t) * 0.58
            + math.sin(2 * math.pi * 1046.5 * t) * 0.30
            + math.sin(2 * math.pi * 1567.98 * t) * math.exp(-max(0.0, t - 0.04) * 12) * 0.18
        )
        out.append(s * env)
    return out


def gen_stamp_thud():
    rng = random.Random(303)
    dur = 0.28
    n = int(dur * SR)
    out = []
    for i in range(n):
        t = i / SR
        freq = 140 * math.exp(-t * 18) + 46
        body = math.sin(2 * math.pi * freq * t) * math.exp(-t * 13)
        slap = rng.uniform(-1, 1) * math.exp(-t * 55) * 0.48
        out.append(body * 0.85 + slap)
    return out


def write_wav(path, samples):
    peak = max((abs(s) for s in samples), default=0.0)
    scale = min(1.0, 0.92 / peak) if peak > 0.92 else 1.0
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        clamped = [max(-0.95, min(0.95, s * scale)) for s in samples]
        raw = struct.pack("<" + "h" * len(clamped), *[int(s * 32767) for s in clamped])
        wf.writeframes(raw)


def build_sfx_track(duration_sec, events, wav_path):
    buf = [0.0] * int(math.ceil(duration_sec * SR))
    cache = {
        "shutter": gen_shutter(),
        "whoosh": gen_whoosh(),
        "card_in": gen_card_in(),
        "bar_ping": gen_bar_ping(),
        "like_pop": gen_like_pop(),
        "collect_chime": gen_collect_chime(),
        "follow_lock": gen_follow_lock(),
        "key_pop": gen_key_pop(),
        "stamp": gen_stamp_thud(),
    }
    for t_sec, kind, gain in events:
        add_sfx(buf, t_sec, cache[kind], gain)
    write_wav(wav_path, buf)


def main():
    ensure_dirs()
    name = "EP01_Shot5_v3_9x16"
    dur = 8.0
    total_frames = int(round(dur * FPS))
    wav_path = OUT / f"{name}_sfx.wav"
    mp4_path = OUT / f"{name}.mp4"

    cfg = {
        "mode": "自拍",
        "chapter": "下期预告",
        "eyebrow": "NEXT EPISODE · 05",
        "title": "下期：六练降两练",
        "titleKey": "肌肉为什么没掉",
        "stamp": "报身高",
        "recStart": 29,
        "durationSeconds": dur,
        "commentAt": 0.45,
        "commentHighlightAt": 1.15,
        "likeAt": 1.92,
        "likeLitAt": 2.13,
        "saveAt": 2.57,
        "saveLitAt": 2.78,
        "followAt": 3.22,
        "followLitAt": 3.45,
        "titleAt": 4.22,
        "keyAt": 5.95,
        "stampAt": 6.75,
        "subtitles": [
            {"start": 0.00, "end": 1.95, "html": '评论区留下你的 <span class="hl">身高体重</span>'},
            {"start": 1.95, "end": 4.15, "html": '点赞收藏 <span class="hl">关注进合集</span>'},
            {"start": 4.15, "end": 5.95, "html": '下期我们讲 <span class="hl">一周六练降到一周两练</span>'},
            {"start": 5.95, "end": 8.10, "html": '肌肉为什么 <span class="hl">没掉</span>'},
        ],
    }

    sfx_events = [
        (0.02, "shutter", 0.55),
        (0.45, "whoosh", 0.36),
        (1.15, "bar_ping", 0.28),
        (1.90, "card_in", 0.28),
        (2.13, "like_pop", 0.62),
        (2.55, "card_in", 0.28),
        (2.78, "collect_chime", 0.62),
        (3.20, "card_in", 0.28),
        (3.45, "follow_lock", 0.66),
        (4.20, "whoosh", 0.40),
        (5.93, "key_pop", 0.56),
        (6.78, "stamp", 0.72),
    ]

    build_sfx_track(dur, sfx_events, wav_path)

    verify_times = [0.9, 2.2, 3.6, 5.0, 6.3, 7.5]
    verify_frame_idxs = {int(round(vt * FPS)): vt for vt in verify_times}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH.as_uri(), wait_until="load")
        page.evaluate("cfg => window.initShot5(cfg)", cfg)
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

            if f_idx in verify_frame_idxs:
                vt = verify_frame_idxs[f_idx]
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
