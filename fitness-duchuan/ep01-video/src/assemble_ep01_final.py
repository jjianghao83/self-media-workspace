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
OPENER_SRC = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\.user_uploaded\media_1796041749744_643c5529.mp4")
SHOT2_V3_SRC = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\.user_uploaded\media_1796105841872_51aac5c0.mp4")
SHOT5_V3_SRC = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\.user_uploaded\media_1796105815901_4bffee2b.mp4")

OPENER_FRAMES_DIR = BASE / "assets" / "cropped" / "opener_frames"
HTML_PATH = BASE / "src" / "shot0_opener_9x16.html"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FPS = 30
SR = 48000


def render_opener_with_subtitles():
    OPENER_FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    VERIFY.mkdir(parents=True, exist_ok=True)
    for f in OPENER_FRAMES_DIR.glob("*.jpg"):
        f.unlink()

    # Extract all exact 30fps frames of opener.mp4 (144 frames = 4.80s)
    subprocess.run([
        FFMPEG, "-y", "-i", str(OPENER_SRC),
        "-vf", "fps=30", "-q:v", "2",
        str(OPENER_FRAMES_DIR / "frame_%04d.jpg")
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    frames = sorted(OPENER_FRAMES_DIR.glob("frame_*.jpg"))
    total_frames = len(frames)
    dur = total_frames / FPS
    print(f"Extracted {total_frames} frames ({dur:.2f}s) from opener.mp4", flush=True)

    # Subtitle timed to the exact 2.00s explosion flash (Photo 1 BEFORE -> Photo 2 AFTER)
    subs = [
        {"start": 0.0, "end": 2.00, "html": '健身一年，我是怎么 <span class="hl">从这样</span>'},
        {"start": 2.00, "end": dur + 0.1, "html": '变成 <span class="hl">这样的？</span>'},
    ]

    out_opener = OUT / "EP01_Shot0_Opener_v2_9x16.mp4"
    verify_idxs = {int(round(1.0 * FPS)): 1.0, int(round(3.2 * FPS)): 3.2}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(HTML_PATH.as_uri(), wait_until="load")
        page.evaluate(
            "([srcs, dur, subs]) => window.initOpener(srcs, dur, subs)",
            [[f.as_uri() for f in frames], dur, subs]
        )
        page.wait_for_timeout(150)

        cmd = [
            FFMPEG, "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
            "-i", str(OPENER_SRC),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart",
            str(out_opener)
        ]
        err_log = OUT / "opener_ffmpeg.log"
        with open(err_log, "wb") as lf:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=lf)

            for idx in range(total_frames):
                t = idx / FPS
                page.evaluate("([i, t]) => window.renderAt(i, t)", [idx, t])
                jpg = page.screenshot(type="jpeg", quality=95)
                proc.stdin.write(jpg)
                if idx in verify_idxs:
                    vt = verify_idxs[idx]
                    (VERIFY / f"EP01_Shot0_Opener_v2_t{vt:.1f}s.jpg").write_bytes(jpg)
                if (idx + 1) % 48 == 0 or idx == total_frames - 1:
                    print(f"[Opener_v2] {idx + 1}/{total_frames} frames", flush=True)

            proc.stdin.close()
            ret = proc.wait()
        browser.close()
        if ret != 0:
            raise RuntimeError(f"FFmpeg opener render failed:\n{err_log.read_text(errors='ignore')}")
        if err_log.exists():
            err_log.unlink()

    print(f"Rendered {out_opener} ({total_frames} frames, {dur:.2f}s)", flush=True)
    return out_opener, dur


def build_seam3_whoosh_wav(total_dur, seam_t, wav_path):
    """Generates a full-length silent stereo track with one sleek 0.30s air-whoosh at Seam 3 (Clip 3 -> Clip 4)."""
    n_total = int(math.ceil(total_dur * SR))
    buf = [0.0] * n_total
    rng = random.Random(777)
    w_dur = 0.30
    w_n = int(w_dur * SR)
    start_idx = int(seam_t * SR)
    lp = 0.0
    for i in range(w_n):
        u = i / w_n
        t = i / SR
        env = (math.sin(math.pi * u) ** 1.7)
        raw = rng.uniform(-1, 1)
        alpha = 0.03 + 0.16 * math.sin(math.pi * u)
        lp = lp + alpha * (raw - lp)
        sub = math.sin(2 * math.pi * (140 + 480 * u) * t) * 0.18
        sample = (lp * 1.2 + sub) * env * 0.38
        pos = start_idx + i
        if 0 <= pos < n_total:
            buf[pos] = sample

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        interleaved = []
        for s in buf:
            v = int(max(-0.95, min(0.95, s)) * 32767)
            interleaved.append(v)
            interleaved.append(v)
        wf.writeframes(struct.pack("<" + "h" * len(interleaved), *interleaved))


def assemble_master(opener_v2, opener_dur):
    clip1 = opener_v2
    clip2 = OUT / "EP01_Shot1_v2_9x16.mp4"
    clip3 = SHOT2_V3_SRC
    clip4 = OUT / "EP01_Shot4_v2_9x16.mp4"
    clip5 = SHOT5_V3_SRC

    total_dur = opener_dur + 7.0 + 8.0 + 10.0 + 8.0
    seam3_t = opener_dur + 7.0 + 8.0 - 0.10  # right across Clip 3 -> Clip 4 shutter!
    whoosh_wav = OUT / "seam3_whoosh.wav"
    build_seam3_whoosh_wav(total_dur, seam3_t, whoosh_wav)

    final_mp4 = OUT / "EP01_FINAL_37.8s_9x16.mp4"

    # Video normalization + planned seam polish:
    # - All 5 clips -> 1080x1920, 30fps, yuv420p (bt709 TV range), consistent SAR 1:1
    # - Seam 1 (Clip1 -> Clip2): crisp 0.12s dip-to-black tail on Clip1 into Clip2 shutter
    # - Seam 2 (Clip2 -> Clip3): direct shutter cut
    # - Seam 3 (Clip3 -> Clip4): direct shutter cut + 0.30s whoosh bridge SFX
    # - Seam 4 (Clip4 -> Clip5): smooth 0.20s dip-to-black tail on Clip4 into Clip5 shutter
    # Audio loudness leveling + 30ms click-free edge fades + soft limiter
    fc = (
        f"[0:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p,fade=t=out:st={opener_dur - 0.12:.2f}:d=0.12[v0];"
        f"[1:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v1];"
        f"[2:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v2];"
        f"[3:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p,fade=t=out:st=9.80:d=0.20[v3];"
        f"[4:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v4];"
        f"[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vout];"
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=-3.5dB,afade=t=out:st={opener_dur - 0.03:.2f}:d=0.03[a0];"
        f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=+4.0dB,afade=t=in:st=0:d=0.03,afade=t=out:st=6.97:d=0.03[a1];"
        f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=0dB,afade=t=in:st=0:d=0.03,afade=t=out:st=7.97:d=0.03[a2];"
        f"[3:a]aresample=48000,aformat=channel_layouts=stereo,volume=+4.5dB,afade=t=in:st=0:d=0.03,afade=t=out:st=9.97:d=0.03[a3];"
        f"[4:a]aresample=48000,aformat=channel_layouts=stereo,volume=0dB,afade=t=in:st=0:d=0.03,afade=t=out:st=7.65:d=0.35[a4];"
        f"[a0][a1][a2][a3][a4]concat=n=5:v=0:a=1[aconcat];"
        f"[aconcat][5:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:attack=3:release=40[aout]"
    )

    cmd = [
        FFMPEG, "-y",
        "-i", str(clip1),
        "-i", str(clip2),
        "-i", str(clip3),
        "-i", str(clip4),
        "-i", str(clip5),
        "-i", str(whoosh_wav),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_mp4)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if whoosh_wav.exists():
        whoosh_wav.unlink()

    # Extract 6 verification frames across all 5 segments of the FINAL encoded master
    check_ts = [1.0, 3.2, 7.8, 17.2, 24.5, 35.5]
    for i, ts in enumerate(check_ts, 1):
        subprocess.run([
            FFMPEG, "-y", "-ss", str(ts), "-i", str(final_mp4),
            "-frames:v", "1", "-vf", "scale=360:640", "-q:v", "3", "-update", "1",
            str(VERIFY / f"FINAL_check_{i:02d}.jpg")
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    subprocess.run([
        FFMPEG, "-y", "-i", str(VERIFY / "FINAL_check_%02d.jpg"),
        "-vf", "tile=6x1", "-q:v", "3", "-frames:v", "1", "-update", "1",
        str(VERIFY / "FINAL_master_strip.jpg")
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Probe final stream & loudness
    r = subprocess.run([FFMPEG, "-i", str(final_mp4), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    for l in r.stderr.splitlines():
        if any(k in l for k in ["Duration:", "Video:", "Audio:", "mean_volume", "max_volume"]):
            print("FINAL:", l.strip(), flush=True)
    print(f"Master complete: {final_mp4} ({final_mp4.stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    op_mp4, op_dur = render_opener_with_subtitles()
    assemble_master(op_mp4, op_dur)
