import json
import subprocess
from pathlib import Path

MJS = r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video\templates\viewfinder-black-gold\assistant\motion.mjs"
PKG = r"c:\Users\luca\Desktop\健身图片\MotionGit-取景镜头·黑金--viewfinder-black-gold-v1.0.0.motion"
BGM_DIR = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video\out\bgm")
TMP_DIR = Path(r"d:\谷歌文件项目\自媒体\fitness-duchuan\ep01-video\params\bgm_queries")
BGM_DIR.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)

REQUESTS = [
    ("01_piano_drums_upbeat", {
        "duration_s": 42,
        "language": "zh-CN",
        "template_category": "lifestyle",
        "template_style": "light upbeat classical piano with crisp modern drums beat, bright elegant stylish, no vocals",
        "text": "轻快古典钢琴搭配利落鼓点节拍，高级感、明快自信、口播纯音乐。"
    }),
    ("02_strings_orchestral_rhythm", {
        "duration_s": 42,
        "language": "zh-CN",
        "template_category": "arts",
        "template_style": "pizzicato strings violin cello classical chamber music with playful rhythmic bounce, instrumental only",
        "text": "轻快古典弦乐小提琴拨弦节奏，优雅跳动、艺术画廊展示纯音乐。"
    }),
    ("03_jazzy_groove_beat", {
        "duration_s": 42,
        "language": "zh-CN",
        "template_category": "business",
        "template_style": "stylish upbeat funky jazz piano groove beat, confident clean rhythm for talking head voiceover, instrumental",
        "text": "利落高级感轻爵士钢琴鼓点律动，干货口播配乐，轻松自信不沉重。"
    }),
    ("04_classical_cinematic_light", {
        "duration_s": 42,
        "language": "zh-CN",
        "template_category": "education",
        "template_style": "classical acoustic guitar violin light baroque upbeat rhythm, bright crisp instrumental",
        "text": "古典吉他与小提琴轻快明亮节奏，适合知识分享与日常实录。"
    }),
]

seen_ids = set()
downloaded = []

for slug, payload in REQUESTS:
    req_path = TMP_DIR / f"{slug}_req.json"
    rec_path = TMP_DIR / f"{slug}_rec.json"
    req_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    r1 = subprocess.run(["node", MJS, "api", PKG, "music-recommend", str(req_path)], capture_output=True)
    if r1.returncode != 0:
        print(f"[{slug}] recommend failed:", r1.stderr.decode("utf-8", errors="ignore").strip())
        continue

    rec_path.write_bytes(r1.stdout)
    data = json.loads(r1.stdout.decode("utf-8"))
    tr = data.get("track", {})
    tid = tr.get("id")
    print(f"[{slug}] -> id={tid} | title={tr.get('title')} ({tr.get('title_zh')}) | dur={tr.get('duration_s')}s | tags={tr.get('music',{}).get('genres')}/{tr.get('music',{}).get('instruments')}")

    if not tid or tid in seen_ids:
        print(f"  (skip duplicate {tid})")
        continue
    seen_ids.add(tid)

    # Ensure unique filename so atomic write never hits existing file
    out_mp3 = BGM_DIR / f"BGM_{len(downloaded)+1:02d}_{tid}.mp3"
    if out_mp3.exists():
        print(f"  (already exists: {out_mp3})")
        downloaded.append((out_mp3, tr))
        continue

    r2 = subprocess.run(["node", MJS, "api", PKG, "music-download", str(rec_path), str(out_mp3)], capture_output=True)
    if r2.returncode != 0:
        print(f"  download failed ({r2.returncode}):", r2.stderr.decode("utf-8", errors="ignore").strip(), r2.stdout.decode("utf-8", errors="ignore").strip())
    else:
        print(f"  DOWNLOADED: {out_mp3} ({out_mp3.stat().st_size // 1024} KB)")
        downloaded.append((out_mp3, tr))

print(f"\nTotal unique tracks ready: {len(downloaded)}")
