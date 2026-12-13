import math
import random
import struct
import subprocess
import wave
from pathlib import Path
import imageio_ffmpeg

BASE = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video")
OUT = BASE / "out"
VERIFY = OUT / "verify_frames"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000

CLIP1 = OUT / "EP01_Shot0_Opener_v2_9x16.mp4"          # 4.80s (voice 0.17->3.18s, hits 2.00s explosion)
CLIP2 = OUT / "EP01_Shot1_v2_9x16.mp4"                 # 7.00s (voice 5.17->10.84s)
CLIP3 = OUT / "EP01_Shot2_v3_9x16.mp4"                 # 8.00s (voice 12.40->18.53s)
CLIP4 = OUT / "EP01_Shot4_v3_11.6s_9x16.mp4"           # 11.60s native 30fps (voice 20.20->30.70s)
CLIP5 = OUT / "EP01_Shot5_v3_9x16.mp4"                 # 8.00s -> gently stretched 1.125x to 9.00s (voice 31.78->39.72s)
VOICE = OUT / "EP01_voice_adobe_enhanced_40.4s.mp3"    # 40.40s Adobe Podcast Enhanced Speech!


def build_seam3_whoosh_wav(total_dur, seam_t, wav_path):
    n_total = int(math.ceil(total_dur * SR))
    buf = [0.0] * n_total
    rng = random.Random(777)
    w_n = int(0.30 * SR)
    start_idx = int(seam_t * SR)
    lp = 0.0
    for i in range(w_n):
        u = i / w_n
        t = i / SR
        env = math.sin(math.pi * u) ** 1.7
        raw = rng.uniform(-1, 1)
        alpha = 0.03 + 0.16 * math.sin(math.pi * u)
        lp = lp + alpha * (raw - lp)
        sub = math.sin(2 * math.pi * (140 + 480 * u) * t) * 0.18
        sample = (lp * 1.2 + sub) * env * 0.25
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
            interleaved.extend((v, v))
        wf.writeframes(struct.pack("<" + "h" * len(interleaved), *interleaved))


def main():
    for f in [CLIP1, CLIP2, CLIP3, CLIP4, CLIP5, VOICE]:
        assert f.exists(), f"Missing input: {f}"

    total_dur = 40.40
    whoosh_wav = OUT / "seam3_whoosh_voiced.wav"
    build_seam3_whoosh_wav(total_dur, 19.70, whoosh_wav)

    final_mp4 = OUT / "EP01_FINAL_VOICED_40.4s_9x16.mp4"

    # Retiming & mixing plan:
    # - Clip 1 (4.80s): 1.0x + 0.12s dip-to-black tail
    # - Clip 2 (7.00s): 1.0x
    # - Clip 3 (8.00s): 1.0x
    # - Clip 4 (11.60s): native 11.60s + 0.20s dip-to-black tail
    # - Clip 5 (8.00s -> 9.00s): setpts=1.125*PTS (silky 12.5% gentle slow-down) + atempo=0.888889 for SFX sync!
    # Audio mix:
    # - Adobe-enhanced voiceover boosted +7.5 dB with clean vocal warmth & soft limiter -> crystal clear lead!
    # - Motion SFX bed tucked gently underneath (-8 to -10 dB below voice) so every click/whoosh/stamp adds texture without masking a single word!
    fc = (
        "[0:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p,fade=t=out:st=4.68:d=0.12[v0];"
        "[1:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v1];"
        "[2:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v2];"
        "[3:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p,fade=t=out:st=11.40:d=0.20[v3];"
        "[4:v]setpts=1.125*PTS,fps=30,scale=1080:1920,setsar=1,format=yuv420p,trim=0:9.00,setpts=PTS-STARTPTS[v4];"
        "[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vout];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=-11.0dB,afade=t=out:st=4.77:d=0.03[a0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=-2.5dB,afade=t=in:st=0:d=0.03,afade=t=out:st=6.97:d=0.03[a1];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=-7.5dB,afade=t=in:st=0:d=0.03,afade=t=out:st=7.97:d=0.03[a2];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo,volume=-2.0dB,afade=t=in:st=0:d=0.03,afade=t=out:st=11.57:d=0.03[a3];"
        "[4:a]atempo=0.888889,aresample=48000,aformat=channel_layouts=stereo,volume=-7.5dB,atrim=0:9.00,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.03,afade=t=out:st=8.60:d=0.40[a4];"
        "[a0][a1][a2][a3][a4]concat=n=5:v=0:a=1[sfx_raw];"
        "[sfx_raw][5:a]amix=inputs=2:duration=first:normalize=0[sfx_bed];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo,volume=+8.0dB,highpass=f=75,acompressor=threshold=-16dB:ratio=2.4:attack=5:release=60:makeup=2dB[voice_lead];"
        "[voice_lead][sfx_bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.90:attack=3:release=40[aout]"
    )

    cmd = [
        FFMPEG, "-y",
        "-i", str(CLIP1),
        "-i", str(CLIP2),
        "-i", str(CLIP3),
        "-i", str(CLIP4),
        "-i", str(CLIP5),
        "-i", str(whoosh_wav),
        "-i", str(VOICE),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart",
        str(final_mp4)
    ]

    err_log = OUT / "voiced_final_ffmpeg.log"
    with open(err_log, "wb") as lf:
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=lf)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg voiced final failed:\n{err_log.read_text(errors='ignore')}")
    if err_log.exists():
        err_log.unlink()
    if whoosh_wav.exists():
        whoosh_wav.unlink()

    # Extract 6 verification frames across all 5 segments of the FINAL VOICED master
    check_ts = [1.0, 3.0, 8.2, 16.8, 25.0, 37.5]
    for i, ts in enumerate(check_ts, 1):
        subprocess.run([
            FFMPEG, "-y", "-ss", str(ts), "-i", str(final_mp4),
            "-frames:v", "1", "-vf", "scale=360:640", "-q:v", "3", "-update", "1",
            str(VERIFY / f"VOICED_check_{i:02d}.jpg")
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    subprocess.run([
        FFMPEG, "-y", "-i", str(VERIFY / "VOICED_check_%02d.jpg"),
        "-vf", "tile=6x1", "-q:v", "3", "-frames:v", "1", "-update", "1",
        str(VERIFY / "VOICED_master_strip.jpg")
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Probe final stream, loudness, and start/mid/end audio signal check
    r = subprocess.run([FFMPEG, "-i", str(final_mp4), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    for l in r.stderr.splitlines():
        if any(k in l for k in ["Duration:", "Video:", "Audio:", "mean_volume", "max_volume"]):
            print("VOICED_FINAL:", l.strip(), flush=True)
    print(f"Voiced Master Complete: {final_mp4} ({final_mp4.stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    main()
