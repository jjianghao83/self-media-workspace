# -*- coding: utf-8 -*-
"""
取景镜头·黑金 风格开头（4.8 秒）：第一张图 → 爆炸碎裂 → 第二张图
画幅 1080x1440 (3:4)，30fps。依赖：pillow numpy imageio-ffmpeg
用法：python make_opener.py            -> 输出 opener.mp4
      python make_opener.py --sheet    -> 只输出抽帧检查图
"""
import math, os, sys, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
IMG1 = os.path.join(HERE, "before.jpg")
IMG2 = os.path.join(HERE, "after.jpg")
OUT = os.path.join(HERE, "opener.mp4")

# ---------------- 可改文字 ----------------
MODE = "延时"          # 顶部模式名（≤4字）
CHAPTER = "开场"       # 右上角章节名
TITLE = "坚持练下来的"  # 标题白字（≤10字）
TITLE_KEY = "变化"     # 金色重点词（≤6字）
STAMP = "自律"         # 红色印章（≤5字）
TAG1, TAG2 = "BEFORE", "AFTER"

# ---------------- 画面参数（按模板 版式4：人物框 110,162,860,860） ----------------
W, H, FPS, DUR = 1080, 1440, 30, 4.8
NF = int(round(DUR * FPS))
BG = np.array([7, 11, 18], np.float32)
GOLD = (242, 167, 27)
RED = (255, 59, 48)
CX0, CY0, CS = 110, 162, 860            # 人物框
CCX, CCY = CX0 + CS / 2, CY0 + CS / 2
T_EXP = 2.0                              # 爆炸时刻
BAR = (110, 1064, 970, 1148)             # 标题条
T_BAR, T_KEY, T_STAMP = 3.0, 3.55, 4.05

F_CN = "C:/Windows/Fonts/msyhbd.ttc"
F_MONO = "C:/Windows/Fonts/consolab.ttf"
rng = np.random.default_rng(7)


def font(p, s):
    return ImageFont.truetype(p, s)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def eo3(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def eob(x, s=1.9):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2


def fade(img, a):
    if a >= 0.999:
        return img
    im = img.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def ac(base, img, x, y):
    """带裁切的 alpha 合成"""
    x, y = int(round(x)), int(round(y))
    w, h = img.size
    x0, y0, x1, y1 = max(0, x), max(0, y), min(base.width, x + w), min(base.height, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    base.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


# ---------------- 素材 ----------------
def square_crop(path, cx, cy):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    s = min(w, h)
    x0 = int(clamp(cx * w - s / 2, 0, w - s)); y0 = int(clamp(cy * h - s / 2, 0, h - s))
    return im.crop((x0, y0, x0 + s, y0 + s))


SRC1 = square_crop(IMG1, 0.43, 0.5)    # 横图取人物中间
SRC2 = square_crop(IMG2, 0.5, 0.505)   # 竖图取胸腹


def zoom(src, s):
    n = src.width
    c = n / s
    o = (n - c) / 2
    return src.resize((CS, CS), Image.LANCZOS, box=(o, o, o + c, o + c))


def rounded_mask(w, h, r, ss=4):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


CARD_MASK = rounded_mask(CS, CS, 24)

# ---------------- 背景（近黑 + 慢慢扩散的金色同心圆） ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
DIST = np.hypot(xx - CCX, yy - CCY)
BASE = BG[None, None, :] * (0.75 + 0.55 * np.exp(-(DIST / 750) ** 2))[..., None]
BASE *= (1 - 0.25 * (yy / H))[..., None]
RING_FALL = np.clip(1.25 - DIST / 1300, 0.15, 1.0) * 26.0
GOLD_V = np.array(GOLD, np.float32) / 255.0
RADIAL_FLASH = (np.exp(-(DIST / 950) ** 2) * 0.8 + 0.2).astype(np.float32)
DIST_SCREEN = np.hypot(xx - W / 2, yy - CCY)


def background(t):
    ph = 22 * t
    r = np.mod(DIST - ph, 110.0)
    r = np.minimum(r, 110.0 - r)
    ring = np.exp(-(r / 1.2) ** 2) * RING_FALL
    return BASE + ring[..., None] * GOLD_V[None, None, :]


# ---------------- 静态 UI（2x 超采样） ----------------
def build_static():
    S = 2
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    g = GOLD + (255,)
    d.rectangle((0, 0, W * S, 3 * S), fill=g)
    d.rectangle((0, (H - 3) * S, W * S, H * S), fill=GOLD + (150,))
    d.line((66 * S, 118 * S, 1014 * S, 118 * S), fill=GOLD + (120,), width=S)
    L = 40
    for (x, y, sx, sy) in [(42, 145, 1, 1), (1038, 145, -1, 1), (42, 1397, 1, -1), (1038, 1397, -1, -1)]:
        d.line((x * S, y * S, (x + sx * L) * S, y * S), fill=g, width=3 * S)
        d.line((x * S, y * S, x * S, (y + sy * L) * S), fill=g, width=3 * S)
    d.rounded_rectangle((470 * S, 30 * S, 610 * S, 86 * S), 10 * S, fill=(8, 8, 10, 230), outline=g, width=int(2.5 * S))
    d.rounded_rectangle((CX0 * S, CY0 * S, (CX0 + CS) * S, (CY0 + CS) * S), 24 * S, outline=g, width=3 * S)
    im = im.resize((W, H), Image.LANCZOS)
    ImageDraw.Draw(im).text((1018, 66), CHAPTER, font=font(F_CN, 30), fill=(245, 245, 245, 255), anchor="rm")
    return im


STATIC = build_static()


def build_glow():
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).rounded_rectangle((CX0, CY0, CX0 + CS, CY0 + CS), 24, outline=255, width=10)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(18)), np.float32) / 255.0
    return a[..., None] * np.array(GOLD, np.float32)[None, None, :] * 0.9


GLOW = build_glow()

# 预渲染文字
MODE_IMG = Image.new("RGBA", (130, 50), (0, 0, 0, 0))
ImageDraw.Draw(MODE_IMG).text((65, 25), MODE, font=font(F_CN, 34), fill=GOLD + (255,), anchor="mm")
F_TIMER = font(F_MONO, 42)
F_TAG = font(F_MONO, 26)
F_TITLE = font(F_CN, 48)
F_KEY = font(F_CN, 54)


def text_img(txt, f, color, pad=8):
    l, t, r, b = f.getbbox(txt)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=color)
    return im


def tag_img(txt):
    l, t, r, b = F_TAG.getbbox(txt)
    w, h = r - l + 36, 46
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 12, fill=(6, 6, 8, 185), outline=GOLD + (255,), width=3)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w // 2 + 4, h // 2), txt, font=F_TAG, fill=GOLD + (255,), anchor="mm")
    d = ImageDraw.Draw(im)
    d.ellipse((10, h // 2 - 4, 18, h // 2 + 4), fill=RED + (255,))
    return im


TAG1_IMG, TAG2_IMG = tag_img(TAG1), tag_img(TAG2)

CHAR_IMGS = [text_img(c, F_TITLE, (255, 255, 255, 255)) for c in TITLE]
KEY_IMG = text_img(TITLE_KEY, F_KEY, GOLD + (255,))
_adv = [F_TITLE.getlength(c) for c in TITLE]
_tw = sum(_adv); _kw = F_KEY.getlength(TITLE_KEY); _gap = 16
TITLE_X0 = (BAR[0] + BAR[2]) / 2 - (_tw + _gap + _kw) / 2
TITLE_CY = (BAR[1] + BAR[3]) / 2


def build_stamp():
    S = 2
    f = font(F_CN, 50 * S)
    l, t, r, b = f.getbbox(STAMP)
    w, h = r - l + 50 * S, b - t + 30 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3 * S, 3 * S, w - 3 * S, h - 3 * S), 8 * S, outline=RED + (255,), width=4 * S)
    d.text((w / 2, h / 2), STAMP, font=f, fill=RED + (255,), anchor="mm")
    a = np.asarray(im.getchannel("A"), np.float32)
    grit = rng.random(a.shape) > 0.12
    im.putalpha(Image.fromarray((a * grit * 0.92).astype(np.uint8)))
    im = im.resize((w // S, h // S), Image.LANCZOS).rotate(-12, Image.BICUBIC, expand=True)
    return im


STAMP_IMG = build_stamp()

# ---------------- 碎片（Voronoi） ----------------
K = 78
seeds = []
for i in range(K):
    if i < 26:
        a, r = rng.random() * 2 * math.pi, rng.random() ** 0.8 * 210
        seeds.append((CS / 2 + r * math.cos(a), CS / 2 + r * math.sin(a)))
    else:
        seeds.append((rng.random() * CS, rng.random() * CS))
seeds = np.array(seeds, np.float32)
LABELS = np.empty((CS, CS), np.int16)
gx = np.arange(CS, dtype=np.float32)
for y0 in range(0, CS, 43):
    gy = np.arange(y0, y0 + 43, dtype=np.float32)
    d2 = (gx[None, None, :] - seeds[:, 0, None, None]) ** 2 + (gy[None, :, None] - seeds[:, 1, None, None]) ** 2
    LABELS[y0:y0 + 43] = np.argmin(d2, axis=0)
edge = np.zeros((CS, CS), bool)
edge[:, 1:] |= LABELS[:, 1:] != LABELS[:, :-1]
edge[1:, :] |= LABELS[1:, :] != LABELS[:-1, :]
EDGE_L = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
EDGE_A = np.asarray(EDGE_L, np.float32) / 255.0
cy_, cx_ = np.mgrid[0:CS, 0:CS].astype(np.float32)
DC = np.hypot(cx_ - CS / 2, cy_ - CS / 2)

S1_END = 1.06


def build_shards():
    content = zoom(SRC1, S1_END).convert("RGBA")
    content.putalpha(CARD_MASK)
    hot = Image.new("RGBA", content.size, (255, 236, 190, 255))
    shards = []
    for k in range(K):
        m = LABELS == k
        ys, xs = np.nonzero(m)
        if len(xs) < 30:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        ml = Image.fromarray((m[y0:y1, x0:x1] * 255).astype(np.uint8))
        crop = content.crop((x0, y0, x1, y1))
        e = ImageChops.subtract(ml, ml.filter(ImageFilter.MinFilter(5)))
        crop = Image.composite(hot.crop((x0, y0, x1, y1)), crop, e.point(lambda v: int(v * 0.8)))
        crop.putalpha(ImageChops.multiply(ml, content.getchannel("A").crop((x0, y0, x1, y1))))
        bcx, bcy = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = bcx - CS / 2, bcy - CS / 2
        dist = math.hypot(dx, dy)
        if dist < 1:
            ang = rng.random() * 2 * math.pi; ux, uy = math.cos(ang), math.sin(ang)
        else:
            ux, uy = dx / dist, dy / dist
        jit = (rng.random() - 0.5) * 0.5
        ux, uy = ux * math.cos(jit) - uy * math.sin(jit), ux * math.sin(jit) + uy * math.cos(jit)
        sp = 900 + 1.7 * dist + rng.random() * 1100
        shards.append(dict(img=crop, cx=CX0 + bcx, cy=CY0 + bcy, vx=ux * sp, vy=uy * sp - 250,
                           zr=0.4 + rng.random() * 1.1 + max(0, 1 - dist / 500) * 1.1,
                           w=(1 if rng.random() < 0.5 else -1) * (120 + rng.random() * 520),
                           fl=rng.random() * math.pi, fw=(2 + rng.random() * 9),
                           life=0.3 + rng.random() * 0.35))
    shards.sort(key=lambda s: s["zr"])
    return shards


SHARDS = build_shards()

# ---------------- 火花 / 余烬 ----------------
NS = 340
SP = dict(
    r0=np.sqrt(rng.random(NS)) * 160, a0=rng.random(NS) * 2 * np.pi,
    ang=rng.random(NS) * 2 * np.pi, spd=500 + rng.random(NS) ** 2 * 2800,
    life=0.35 + rng.random(NS) * 0.95, wid=rng.integers(2, 6, NS))
NE = 130
EM = dict(x=CCX + (rng.random(NE) - 0.5) * 700, y=CCY + (rng.random(NE) - 0.5) * 700,
          vx=(rng.random(NE) - 0.5) * 380, vy=(rng.random(NE) - 0.5) * 380 - 120,
          life=1.4 + rng.random(NE) * 1.4, r=1.2 + rng.random(NE) * 2.2, ph=rng.random(NE) * 6.28)


def drag_pos(v, tau, k=1.9):
    return v * (1 - math.exp(-k * tau)) / k


def spark_layer(t):
    tau = t - T_EXP
    lay = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(lay)
    k, g = 2.3, 520.0
    alive = False
    for i in range(NS):
        f = tau / SP["life"][i]
        if f >= 1:
            continue
        alive = True
        vx0 = math.cos(SP["ang"][i]) * SP["spd"][i]; vy0 = math.sin(SP["ang"][i]) * SP["spd"][i]
        px = CCX + SP["r0"][i] * math.cos(SP["a0"][i]) + vx0 * (1 - math.exp(-k * tau)) / k
        py = CCY + SP["r0"][i] * math.sin(SP["a0"][i]) + vy0 * (1 - math.exp(-k * tau)) / k + 0.5 * g * tau * tau
        e = math.exp(-k * tau)
        vx, vy = vx0 * e, vy0 * e + g * tau
        if f < 0.2:
            c = (255, 248, 225)
        elif f < 0.55:
            c = (255, 196, 90)
        else:
            c = (255, 120, 35)
        it = (1 - f) ** 1.2
        c = tuple(int(v * it) for v in c)
        d.line((px, py, px - vx * 0.03, py - vy * 0.03), fill=c, width=int(SP["wid"][i]))
    # 余烬：爆炸后一直飘到结尾
    for i in range(NE):
        f = tau / EM["life"][i]
        if f >= 1:
            continue
        alive = True
        px = EM["x"][i] + EM["vx"][i] * tau; py = EM["y"][i] + EM["vy"][i] * tau
        fl = 0.55 + 0.45 * math.sin(EM["ph"][i] + tau * 13)
        it = math.sin(math.pi * clamp(f * 1.2)) * fl
        r = EM["r"][i]
        d.ellipse((px - r, py - r, px + r, py + r), fill=(int(255 * it), int(185 * it), int(70 * it)))
    if not alive:
        return None
    a = np.asarray(lay, np.float32)
    glow = np.asarray(lay.filter(ImageFilter.GaussianBlur(6)), np.float32)
    return a + glow * 1.6


def blast_add(t):
    """闪白 + 火球 + 冲击波（加色）"""
    tau = t - T_EXP
    out = None
    if tau >= 0 and tau < 0.9:
        fl = 0.95 * math.exp(-tau / 0.04)
        R = 120 + 950 * (1 - math.exp(-tau / 0.12))
        core_i = 0.62 * math.exp(-tau / 0.12)
        p = clamp(tau / 0.62)
        rr = 70 + 1350 * eo3(p); ww = 12 + 55 * tau; ri = 0.72 * (1 - p) ** 1.3
        core = np.exp(-(DIST / R) ** 2) * core_i
        ring = np.exp(-((DIST - rr) / ww) ** 2) * ri + np.exp(-((DIST - rr * 0.68) / (ww * 1.6)) ** 2) * ri * 0.45
        out = (RADIAL_FLASH * fl)[..., None] * np.array([255, 242, 220], np.float32) \
            + core[..., None] * np.array([255, 165, 60], np.float32) \
            + ring[..., None] * np.array([255, 218, 150], np.float32)
    elif -0.28 < tau < 0:          # 爆炸前向内收缩的亮点
        p = (tau + 0.28) / 0.28
        R = 30 + 110 * p
        out = (np.exp(-(DIST / R) ** 2) * 1.3 * p ** 3)[..., None] * np.array([255, 220, 160], np.float32)
    return out


# ---------------- 人物框内容 ----------------
def card_content(t):
    if t < T_EXP:
        s = 1.0 + (S1_END - 1.0) * eo3((t - 0.2) / (T_EXP - 0.2))
        im = zoom(SRC1, s)
        if t > 1.5:                # 裂纹从中心蔓延
            p = clamp((t - 1.5) / (T_EXP - 1.5))
            rc = p ** 1.4 * 700
            vis = EDGE_A * np.clip((rc - DC) / 50, 0, 1)
            gl = np.asarray(Image.fromarray((vis * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
            a = np.asarray(im, np.float32)
            a = a * (1 + 0.25 * p ** 2) + vis[..., None] * np.array([255, 240, 200]) + gl[..., None] * np.array(GOLD) * 1.8
            im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        return im
    tau = t - T_EXP
    s = 1.2 - 0.2 * eo3(tau / 0.6) + 0.035 * clamp((tau - 0.6) / (DUR - T_EXP - 0.6))
    return zoom(SRC2, s)


# ---------------- 叠加 UI（每帧） ----------------
def overlay(t):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 刻度
    hl = 560 + 170 * math.sin(t * 0.9); hr = 960 - 170 * math.sin(t * 0.8)
    for y in range(233, 1170, 30):
        on = abs(y - hl) < 50
        d.line((18, y, 50 if on else 38, y), fill=(GOLD + (255,)) if on else (120, 120, 120, 150), width=2)
        on = abs(y - hr) < 50
        d.line((1030 if on else 1042, y, 1062, y), fill=(GOLD + (255,)) if on else (120, 120, 120, 150), width=2)
    # 录制计时
    if (t % 1.0) < 0.7:
        d.ellipse((58, 53, 74, 69), fill=RED + (255,))
    d.text((86, 61), "00:%02d" % int(t), font=F_TIMER, fill=(250, 250, 250, 255), anchor="lm")
    # 模式名翻入
    sy = eob((t - 0.12) / 0.35)
    if sy > 0.02:
        h = max(1, int(MODE_IMG.height * sy))
        m = MODE_IMG.resize((MODE_IMG.width, h), Image.BICUBIC)
        ac(ov, m, 540 - m.width / 2, 58 - h / 2)
    # BEFORE / AFTER 标签
    if t < T_EXP:
        a = clamp((t - 0.45) / 0.2)
        if a > 0:
            ac(ov, fade(TAG1_IMG, a), CX0 + 24, CY0 + 24)
    else:
        p = eob((t - T_EXP - 0.35) / 0.3)
        if p > 0.02:
            tg = TAG2_IMG.resize((max(1, int(TAG2_IMG.width * p)), max(1, int(TAG2_IMG.height * p))), Image.BICUBIC)
            ac(ov, fade(tg, clamp(p)), CX0 + 24, CY0 + 24)
    # 自动对焦框
    if 0.4 < t < 1.4:
        p = eo3((t - 0.4) / 0.45)
        fw = 800 - (800 - 380) * p
        cx, cy = CCX, CCY - 30
        blink = not (1.0 < t < 1.06 or 1.12 < t < 1.18)
        a = int(255 * clamp((1.4 - t) / 0.15)) if blink else 0
        if a > 0:
            x0, y0, x1, y1 = cx - fw / 2, cy - fw / 2, cx + fw / 2, cy + fw / 2
            L = 54
            c = GOLD + (a,)
            for (x, y, sx, sy2) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
                d.line((x, y, x + sx * L, y), fill=c, width=5)
                d.line((x, y, x, y + sy2 * L), fill=c, width=5)
            d.line((cx - 16, cy, cx + 16, cy), fill=c, width=3)
            d.line((cx, cy - 16, cx, cy + 16), fill=c, width=3)
    # 标题条
    if t >= T_BAR:
        p = eo3((t - T_BAR) / 0.28)
        bw = (BAR[2] - BAR[0]) * p
        mx = (BAR[0] + BAR[2]) / 2
        d.rounded_rectangle((mx - bw / 2, BAR[1], mx + bw / 2, BAR[3]), 8, fill=(8, 8, 10, 235),
                            outline=GOLD + (255,), width=3)
        # 逐字出现
        x = TITLE_X0
        for i, ci in enumerate(CHAR_IMGS):
            ta = T_BAR + 0.12 + i * 0.05
            a = clamp((t - ta) / 0.08)
            if a > 0:
                ac(ov, fade(ci, a), x - 8, TITLE_CY - ci.height / 2 + 8 * (1 - a))
            x += _adv[i]
        # 重点词落下
        if t >= T_KEY:
            s = eob((t - T_KEY) / 0.3, 2.6)
            s = 1.7 - 0.7 * s
            kw, kh = int(KEY_IMG.width * s), int(KEY_IMG.height * s)
            ki = fade(KEY_IMG.resize((kw, kh), Image.BICUBIC), clamp((t - T_KEY) / 0.1))
            kx = x + _gap + _kw / 2
            ac(ov, ki, kx - kw / 2, TITLE_CY - kh / 2)
            u = eo3((t - T_KEY - 0.08) / 0.22)
            if u > 0:
                d.line((kx - _kw / 2, TITLE_CY + 34, kx - _kw / 2 + _kw * u, TITLE_CY + 34), fill=GOLD + (255,), width=4)
        # 扫光
        if 3.75 < t < 4.2:
            sw = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            q = (t - 3.75) / 0.45
            sx = BAR[0] - 120 + (BAR[2] - BAR[0] + 240) * q
            ImageDraw.Draw(sw).polygon([(sx, BAR[1]), (sx + 60, BAR[1]), (sx + 20, BAR[3]), (sx - 40, BAR[3])], fill=(255, 255, 255, 70))
            m = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m).rounded_rectangle(BAR, 8, fill=255)
            sw.putalpha(ImageChops.multiply(sw.getchannel("A"), m))
            ov.alpha_composite(sw)
    # 印章
    if t >= T_STAMP:
        tau = t - T_STAMP
        s = 1 + 1.4 * (1 - clamp(tau / 0.1)) ** 2
        if tau > 0.1:
            s = 1 - 0.05 * math.sin((tau - 0.1) * 40) * math.exp(-(tau - 0.1) / 0.06)
        st = STAMP_IMG.resize((int(STAMP_IMG.width * s), int(STAMP_IMG.height * s)), Image.BICUBIC)
        st = fade(st, clamp(tau / 0.05))
        ac(ov, st, 902 - st.width / 2, 1150 - st.height / 2)
    return ov


def shake(t):
    A = 0.0
    if 1.6 <= t < T_EXP:
        A = 7 * ((t - 1.6) / 0.4) ** 2
    elif t >= T_EXP:
        A = 30 * math.exp(-(t - T_EXP) / 0.13)
    if t >= T_STAMP:
        A += 9 * math.exp(-(t - T_STAMP) / 0.06)
    if A < 0.3:
        return 0, 0
    r = np.random.default_rng(int(t * 1000))
    return int(round((r.random() - 0.5) * 2 * A)), int(round((r.random() - 0.5) * 2 * A))


def render(fi):
    t = fi / FPS
    bg = background(t) + GLOW
    frame = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB")
    frame.paste(card_content(t), (CX0, CY0), CARD_MASK)
    frame = frame.convert("RGBA")
    frame.alpha_composite(STATIC)
    frame.alpha_composite(overlay(t))
    frame = frame.convert("RGB")
    # 碎片飞散
    if t >= T_EXP:
        tau = t - T_EXP
        for s in SHARDS:
            a = 1.0 if tau < 0.15 else 1 - (tau - 0.15) / s["life"]
            if a <= 0:
                continue
            sc = 1 + s["zr"] * tau
            sx = max(0.18, abs(math.cos(s["fl"] + s["fw"] * tau)))
            im = s["img"]
            w, h = max(2, int(im.width * sc * sx)), max(2, int(im.height * sc))
            im = im.resize((w, h), Image.BILINEAR).rotate(s["w"] * tau, Image.BILINEAR, expand=True)
            im = fade(im, a)
            px = s["cx"] + drag_pos(s["vx"], tau)
            py = s["cy"] + drag_pos(s["vy"], tau) + 0.5 * 1500 * tau * tau
            frame.paste(im, (int(px - im.width / 2), int(py - im.height / 2)), im)
    arr = np.asarray(frame, np.float32)
    add = blast_add(t)
    if add is not None:
        arr = arr + add
    if t >= T_EXP:
        sp = spark_layer(t)
        if sp is not None:
            arr = arr + sp
    arr = np.clip(arr, 0, 255)
    # 色差
    if T_EXP <= t < T_EXP + 0.25:
        k = int(round(14 * (1 - (t - T_EXP) / 0.25)))
        if k:
            arr[..., 0] = np.roll(arr[..., 0], k, axis=1)
            arr[..., 2] = np.roll(arr[..., 2], -k, axis=1)
    img = Image.fromarray(arr.astype(np.uint8))
    # 推镜 + 震屏
    z = 1 + 0.06 * math.exp(-(t - T_EXP) / 0.15) if t >= T_EXP else 1.0
    dx, dy = shake(t)
    if z > 1.002:
        cw, ch = W / z, H / z
        ox, oy = (W - cw) / 2, (H - ch) / 2
        img = img.resize((W, H), Image.BILINEAR, box=(ox, oy, ox + cw, oy + ch))
    if dx or dy:
        canvas = Image.new("RGB", (W, H), tuple(int(v) for v in BG))
        canvas.paste(img, (dx, dy))
        img = canvas
    # 开镜：光圈打开
    if t < 0.4:
        p = eo3(t / 0.4)
        R = p * 1150
        a = np.asarray(img, np.float32)
        m = np.clip((R - DIST_SCREEN) / 6, 0, 1)
        ring = np.exp(-((DIST_SCREEN - R) / 5) ** 2) * (1 - p)
        a = a * m[..., None] + ring[..., None] * np.array(GOLD, np.float32)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return img


# ---------------- 音效（程序合成） ----------------
def make_audio(path):
    sr = 48000
    n = int(sr * DUR)
    out = np.zeros(n + sr, np.float64)
    r = np.random.default_rng(3)

    def tt(sec):
        return np.arange(int(sec * sr)) / sr

    def lp(x, k):
        y = np.convolve(x, np.ones(k) / k, mode="same")
        return y / (np.std(y) + 1e-9)

    def put(sig, t0, vol):
        i = int(t0 * sr)
        out[i:i + len(sig)] += vol * sig[: len(out) - i]

    # 快门
    t = tt(0.05)
    put((r.standard_normal(len(t)) - lp(r.standard_normal(len(t)), 6) * 0.3) * np.exp(-t / 0.004) + np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.01), 0.02, 0.55)
    put(r.standard_normal(len(t)) * np.exp(-t / 0.006) * 0.8 + np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.012), 0.085, 0.45)
    # 对焦提示音
    t = tt(0.06)
    beep = np.sin(2 * np.pi * 2750 * t) * (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.03)
    put(beep, 0.85, 0.16); put(beep, 0.95, 0.16)
    # 蓄力
    L = T_EXP - 1.2
    t = tt(L); p = t / L
    nz = lp(r.standard_normal(len(t)), 40) * (1 - p) + lp(r.standard_normal(len(t)), 5) * p
    sweep = np.sin(2 * np.pi * np.cumsum(150 + 800 * p ** 2) / sr)
    put((nz * 0.6 + sweep * 0.4) * p ** 2.4, 1.2, 0.42)
    # 爆炸
    t = tt(1.8)
    f = 30 + 75 * np.exp(-t / 0.15)
    sub = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.55)
    body = lp(r.standard_normal(len(t)), 30) * np.exp(-t / 0.33)
    crack = r.standard_normal(len(t)) * np.exp(-t / 0.025)
    rumble = lp(r.standard_normal(len(t)), 260) * np.exp(-t / 0.9)
    put(sub * 0.95 + body * 0.55 + crack * 0.6 + rumble * 0.45, T_EXP, 1.0)
    # 碎片落地
    for _ in range(45):
        t0 = T_EXP + 0.07 + r.exponential(0.3)
        if t0 > DUR - 0.1:
            continue
        t = tt(0.01)
        put(r.standard_normal(len(t)) * np.exp(-t / 0.002), t0, 0.12 * r.random() * math.exp(-(t0 - T_EXP) / 0.6))
    # 标题条呼啸
    t = tt(0.35)
    nz = lp(r.standard_normal(len(t)), 6) - lp(r.standard_normal(len(t)), 30) * 0.5
    put(nz * np.sin(np.pi * t / 0.35) ** 2, T_BAR - 0.1, 0.22)
    # 重点词
    t = tt(0.5)
    put((np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t / 0.22), T_KEY, 0.12)
    # 盖章
    t = tt(0.3)
    put(np.sin(2 * np.pi * 105 * t) * np.exp(-t / 0.09) + lp(r.standard_normal(len(t)), 10) * np.exp(-t / 0.03) * 0.6, T_STAMP - 0.015, 0.75)

    out = out[:n]
    fade_out = np.ones(n); m = int(0.25 * sr); fade_out[-m:] = np.linspace(1, 0, m)
    out = np.tanh(out * 1.1) * fade_out
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.85
    pcm = (np.repeat(out[:, None], 2, axis=1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


def main():
    if "--sheet" in sys.argv:
        times = [0.15, 0.6, 1.1, 1.85, 2.0, 2.07, 2.17, 2.33, 2.6, 3.2, 3.8, 4.7]
        th = [render(int(round(t * FPS))).resize((270, 360), Image.LANCZOS) for t in times]
        sheet = Image.new("RGB", (270 * 6, 360 * 2))
        for i, im in enumerate(th):
            ImageDraw.Draw(im).text((8, 336), "%.2fs" % times[i], fill=(0, 255, 0))
            sheet.paste(im, ((i % 6) * 270, (i // 6) * 360))
        sheet.save(os.path.join(HERE, "check_sheet.jpg"), quality=90)
        return
    wav = os.path.join(HERE, "opener_sfx.wav")
    make_audio(wav)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(NF):
        p.stdin.write(render(fi).tobytes())
        if fi % 30 == 0:
            print("frame", fi, "/", NF, flush=True)
    p.stdin.close()
    p.wait()
    print("done ->", OUT)


if __name__ == "__main__":
    main()
