import math
import random
import re
import struct
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

BASE = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video")
FOOD_DIR = BASE / "assets" / "food"
OPT_DIR = BASE / "assets" / "food_opt"
OUT = BASE / "out"
VERIFY = OUT / "verify_frames"
HTML_PATH = BASE / "src" / "shot4_gallery_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000

# Captions matched to the actual 18 dishes inspected in contact_sheet.jpg
FOOD_META = [
    ("MEAL 01", "牛肉拌粉"),
    ("MEAL 02", "招牌米线"),
    ("MEAL 03", "砂锅煲仔饭"),
    ("MEAL 04", "偶尔脆皮炸鸡"),
    ("MEAL 05", "食堂紫米餐"),
    ("MEAL 06", "双卤大鸡腿饭"),
    ("MEAL 07", "烧鸭鸡腿饭"),
    ("MEAL 08", "牛肉鲍鱼饭"),
    ("MEAL 09", "鸡排滑蛋饭"),
    ("MEAL 10", "香酥鸡块"),
    ("MEAL 11", "番茄鸡肉饭"),
    ("MEAL 12", "热辣麻辣烫"),
    ("MEAL 13", "小炒肉两碗饭"),
    ("MEAL 14", "周末肉蟹煲"),
    ("MEAL 15", "铁锅鸡公煲"),
    ("MEAL 16", "夜宵小菜饮料"),
    ("MEAL 17", "扬州炒饭"),
    ("MEAL 18", "连吃鸡腿饭"),
]


def prepare_food_photos():
    OPT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)

    raw_files = sorted(FOOD_DIR.glob("*.jpg"))
    assert len(raw_files) == 18, f"Expected 18 food images, got {len(raw_files)}"

    photos = []
    for idx, src in enumerate(raw_files):
        dst = OPT_DIR / f"food_{idx + 1:02d}.jpg"
        # Resize max dimension to 1080 preserving EXACT natural aspect ratio (zero distortion!)
        subprocess.run([
            FFMPEG, "-y", "-i", str(src),
            "-vf", "scale='if(gt(iw,ih),min(1080,iw),-2)':'if(gt(iw,ih),-2,min(1080,ih))'",
            "-q:v", "2", "-frames:v", "1", "-update", "1", str(dst)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # Read exact output dimensions
        r = subprocess.run([FFMPEG, "-i", str(dst)], capture_output=True, text=True)
        m = re.search(r"(\d{3,4})x(\d{3,4})", r.stderr)
        w, h = int(m.group(1)), int(m.group(2))
        tag, name = FOOD_META[idx]
        photos.append({
            "uri": dst.as_uri(),
            "w": w,
            "h": h,
            "tag": tag,
            "name": name,
        })
    print(f"Optimized all {len(photos)} food photos preserving exact natural aspect ratios.", flush=True)
    return photos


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


def gen_air_whoosh(dur=0.45, f0=180, f1=640):
    rng = random.Random(202)
    n = int(dur * SR)
    out = []
    lp = 0.0
    for i in range(n):
        u = i / n
        t = i / SR
        env = math.sin(math.pi * u) ** 1.8
        raw = rng.uniform(-1, 1)
        alpha = 0.025 + 0.14 * math.sin(math.pi * u)
        lp = lp + alpha * (raw - lp)
        sub = math.sin(2 * math.pi * (f0 + (f1 - f0) * u) * t) * 0.10
        out.append((lp * 1.3 + sub) * env)
    return out


def gen_finale_chord():
    dur = 1.2
    n = int(dur * SR)
    out = []
    # Warm subtle cinema low-mid swell (C3 + G3 + D4 + E4)
    freqs = [130.81, 196.0, 293.66, 329.63]
    for i in range(n):
        t = i / SR
        env = (1 - math.exp(-t * 8)) * math.exp(-t * 2.1)
        s = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        out.append(s * env * 0.55)
    return out


def build_sfx(dur, hero_starts, finale_start, wav_path):
    buf = [0.0] * int(math.ceil(dur * SR))
    add_sfx(buf, 0.02, gen_shutter(), 0.52)
    whoosh = gen_air_whoosh()
    for hs in hero_starts:
        add_sfx(buf, hs + 0.08, whoosh, 0.32)
    add_sfx(buf, finale_start, gen_finale_chord(), 0.55)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        clamped = [max(-0.95, min(0.95, s)) for s in buf]
        wf.writeframes(struct.pack("<" + "h" * len(clamped), *[int(s * 32767) for s in clamped]))


def main():
    photos = prepare_food_photos()
    dur = 11.6
    total_frames = int(round(dur * FPS))
    finale_start = 9.0

    # 5 signature center hero pop-outs spaced cleanly across 11.6s gallery cruise
    heroes = [
        {"photoIdx": 5, "start": 1.05, "dur": 1.75},   # 06 双卤大鸡腿饭 (landscape)
        {"photoIdx": 3, "start": 2.65, "dur": 1.75},   # 04 脆皮炸鸡 (portrait)
        {"photoIdx": 13, "start": 4.25, "dur": 1.75},  # 14 肉蟹煲 (landscape)
        {"photoIdx": 15, "start": 5.85, "dur": 1.75},  # 16 夜宵小菜饮料 (landscape)
        {"photoIdx": 7, "start": 7.35, "dur": 1.65},   # 08 牛肉鲍鱼饭 (portrait)
    ]

    # Subtitles locked to the exact spoken clause timestamps of the user's voiceover!
    cfg = {
        "durationSeconds": dur,
        "recStart": 19,
        "finaleStart": finale_start,
        "finaleIdx": 17,  # 18 双大鸡腿饭 (iconic near-vertical hero finale!)
        "photos": photos,
        "heroes": heroes,
        "subtitles": [
            {"start": 0.00, "end": 2.50, "html": '我练满半年后 <span class="hl">就不算热量了</span>'},
            {"start": 2.50, "end": 4.35, "html": '平时正餐 <span class="hl">鸡腿饭</span> 或者外卖'},
            {"start": 4.35, "end": 5.95, "html": '<span class="hl">少油少盐</span> 就行了'},
            {"start": 5.95, "end": 8.70, "html": '一周偶尔一两次 <span class="hl">夜宵奶茶</span>'},
            {"start": 8.70, "end": 11.70, "html": '线条照样在，<span class="hl">腹肌也一直在线</span>'},
        ],
    }

    wav_path = OUT / "EP01_Shot4_v3_11.6s_sfx.wav"
    mp4_path = OUT / "EP01_Shot4_v3_11.6s_9x16.mp4"
    err_log = OUT / "shot4_v3_ffmpeg.log"
    build_sfx(dur, [h["start"] for h in heroes], finale_start, wav_path)

    verify_times = [1.2, 3.4, 5.1, 7.2, 10.2]
    verify_idxs = {int(round(vt * FPS)): vt for vt in verify_times}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH.as_uri(), wait_until="load")
        page.evaluate("cfg => window.initGallery(cfg)", cfg)
        page.wait_for_timeout(300)

        cmd = [
            FFMPEG, "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart",
            str(mp4_path)
        ]
        with open(err_log, "wb") as lf:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=lf)

            for idx in range(total_frames):
                t = idx / FPS
                page.evaluate("t => window.renderAt(t)", t)
                jpg = page.screenshot(type="jpeg", quality=95)
                proc.stdin.write(jpg)
                if idx in verify_idxs:
                    vt = verify_idxs[idx]
                    (VERIFY / f"EP01_Shot4_v3_t{vt:.1f}s.jpg").write_bytes(jpg)
                if (idx + 1) % 60 == 0 or idx == total_frames - 1:
                    print(f"[EP01_Shot4_v3_11.6s] {idx + 1}/{total_frames} frames", flush=True)

            proc.stdin.close()
            ret = proc.wait()
        browser.close()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed:\n{err_log.read_text(errors='ignore')}")
        if err_log.exists():
            err_log.unlink()

    if wav_path.exists():
        wav_path.unlink()
    print(f"Rendered {mp4_path} ({total_frames} frames, {dur}s)", flush=True)


if __name__ == "__main__":
    main()
