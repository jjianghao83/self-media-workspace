import json
import subprocess
from pathlib import Path
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
UP_DIR = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\.user_uploaded")
OUT_DIR = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video\out")
BROWSER_UPLOADS = Path(r"C:\Users\luca\.gemini\antigravity\brain\25ce3f21-79db-4f66-9fa7-737197fa601a\browser_sandbox\uploads")
PARAMS_DIR = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video\params")

# Exact speech-aligned timeline (total = 40.40s)
# Each segment: (filename, src_start, src_end, slot_start, slot_dur, pad_lead_ms)
SEGMENTS = [
    # Shot 1 (4.80s): speech 0.97->3.98s; start at 0.80s -> speech plays at 0.17->3.18s, "从这样" ends at 1.96s right before 2.00s explosion!
    ("uploaded_media_0_1796109117512.m4a", 0.80, 4.20, 0.00, 4.80, 0),
    # Shot 2 (7.00s): speech 1.06->6.73s; start at 0.81s -> speech plays at 0.25->5.92s inside 7.00s slot!
    ("uploaded_media_1_1796109117512.m4a", 0.81, 6.95, 4.80, 7.00, 120),
    # Shot 3 (8.00s): speech 1.19->7.30s; start at 0.94s -> speech plays at 0.25->6.36s, hitting cards at 0.60/2.65/4.94s!
    ("uploaded_media_2_1796109117512.m4a", 0.94, 7.55, 11.80, 8.00, 350),
    # Shot 4 (11.60s): speech 1.80->12.31s; start at 1.55s -> speech plays at 0.25->10.76s cleanly inside 11.60s gallery!
    ("uploaded_media_3_1796109117512.m4a", 1.55, 12.50, 19.80, 11.60, 150),
    # Shot 5 (9.00s): speech 0.96->8.85s; start at 0.72s -> speech plays at 0.24->8.13s cleanly inside 9.00s triple-combo!
    ("uploaded_media_4_1796109117512.m4a", 0.72, 9.05, 31.40, 9.00, 150),
]

TOTAL_DUR = 40.40


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BROWSER_UPLOADS.mkdir(parents=True, exist_ok=True)

    inputs = []
    fc_parts = []
    mix_labels = []

    # Base silent bed of exact length TOTAL_DUR (48kHz stereo)
    fc_parts.append(f"aevalsrc=0:channel_layout=stereo:sample_rate=48000:duration={TOTAL_DUR:.2f}[bed]")
    mix_labels.append("[bed]")

    timeline_info = []
    for idx, (fname, s0, s1, slot_start, slot_dur, lead_ms) in enumerate(SEGMENTS):
        src = UP_DIR / fname
        assert src.exists(), f"Missing {src}"
        inputs.extend(["-i", str(src)])
        clip_dur = s1 - s0
        delay_ms = int(round(slot_start * 1000)) + lead_ms
        fc_parts.append(
            f"[{idx}:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS,"
            f"aresample=48000,aformat=channel_layouts=stereo,"
            f"afade=t=in:st=0:d=0.025,afade=t=out:st={clip_dur - 0.03:.3f}:d=0.03,"
            f"adelay={delay_ms}|{delay_ms}[seg{idx}]"
        )
        mix_labels.append(f"[seg{idx}]")
        timeline_info.append({
            "shot": idx + 1,
            "file": fname,
            "src_start": s0,
            "src_end": s1,
            "slot_start": slot_start,
            "slot_dur": slot_dur,
            "audio_placed_at": delay_ms / 1000.0,
        })

    fc_parts.append(
        "".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0,atrim=0:{TOTAL_DUR:.2f}[vout]"
    )
    fc = ";".join(fc_parts)

    wav_out = OUT_DIR / "EP01_voice_raw_40.4s.wav"
    mp3_out = OUT_DIR / "EP01_voice_raw_40.4s.mp3"
    staged_mp3 = BROWSER_UPLOADS / "EP01_voice_raw_40.4s.mp3"

    # Export lossless WAV
    subprocess.run(
        [FFMPEG, "-y", *inputs, "-filter_complex", fc, "-map", "[vout]", "-c:a", "pcm_s16le", str(wav_out)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    # Export high-bitrate MP3 for Adobe Podcast Enhance (fast upload, clean quality)
    subprocess.run(
        [FFMPEG, "-y", "-i", str(wav_out), "-c:a", "libmp3lame", "-b:a", "256k", str(mp3_out)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    staged_mp3.write_bytes(mp3_out.read_bytes())

    (PARAMS_DIR / "voice_timeline.json").write_text(
        json.dumps({"total_duration": TOTAL_DUR, "segments": timeline_info}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    r = subprocess.run([FFMPEG, "-i", str(mp3_out), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    for l in r.stderr.splitlines():
        if any(k in l for k in ["Duration:", "Audio:", "mean_volume", "max_volume"]):
            print(l.strip())
    print("Staged for browser:", staged_mp3, f"({staged_mp3.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
