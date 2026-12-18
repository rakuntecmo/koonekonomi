"""SIFIRDAN EKONOMİ — 'Zam geldi ama neden hissetmiyorsun?' videosu.
Kullanım:
  python3 -I render.py <timeline.json> <voice.wav> <cikti_dizini> [--frames 0.5,3.2,...]
"""
import sys, math, json, subprocess, random, bisect, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FD = '/usr/share/fonts/opentype/inter/'
YEL = (255, 214, 10); WHITE = (255, 255, 255); RED = (255, 92, 92); GRN = (70, 225, 140)
BLK = (10, 10, 20); GREY = (150, 155, 175)
TAIL = 0.9

# ---------------- yardımcılar ----------------
_fc = {}
def F(sz, bold=True):
    k = (sz, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + ('Inter-ExtraBold.otf' if bold else 'Inter-Regular.otf'), sz)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, x): return a + (b - a) * x
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return 3 * x * x - 2 * x ** 3
def ease_back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

_tc = {}
def text_layer(s, size, fill, stroke=0, sf=BLK, bold=True):
    k = (s, size, fill, stroke, sf, bold)
    if k in _tc: return _tc[k]
    f = F(size, bold)
    l, t, r, b = f.getbbox(s, stroke_width=stroke)
    pad = stroke + 6
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf)
    _tc[k] = im
    return im

def put(img, layer, cx, cy, scale=1.0, rot=0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1.0) > 1e-3:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.LANCZOS)
    if rot:
        layer = layer.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1:
        a = layer.getchannel('A').point(lambda v: int(v * alpha))
        layer = layer.copy(); layer.putalpha(a)
    img.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)

def T(img, s, cx, cy, size, fill=WHITE, stroke=0, scale=1.0, rot=0, alpha=1.0, bold=True, sf=BLK):
    put(img, text_layer(s, size, fill, stroke, sf, bold), cx, cy, scale, rot, alpha)

def rrect(d, box, r, fill, outline=None, width=0):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def badge(img, d, cx, cy, s, fill, size=70, scale=1.0, rot=0):
    lay = text_layer(s, size, WHITE, 5, (0, 0, 0))
    w, h = lay.width + 50, lay.height + 26
    b = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(b).rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=fill + (255,), outline=(255, 255, 255, 255), width=6)
    b.alpha_composite(lay, ((w - lay.width) // 2, (h - lay.height) // 2))
    put(img, b, cx, cy, scale, rot)

def arrow(d, cx, cy, size, up, fill):
    s = size
    if up:
        pts = [(cx, cy - s), (cx + s * .8, cy), (cx + s * .35, cy), (cx + s * .35, cy + s), (cx - s * .35, cy + s), (cx - s * .35, cy), (cx - s * .8, cy)]
    else:
        pts = [(cx, cy + s), (cx + s * .8, cy), (cx + s * .35, cy), (cx + s * .35, cy - s), (cx - s * .35, cy - s), (cx - s * .35, cy), (cx - s * .8, cy)]
    d.polygon(pts, fill=fill, outline=(255, 255, 255))

# ---------------- arka plan ----------------
def make_bg():
    top = np.array([7, 9, 32], dtype=np.float32); bot = np.array([34, 22, 78], dtype=np.float32)
    g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    arr = (top * (1 - g) + bot * g) * np.ones((1, W, 1), dtype=np.float32)
    im = Image.fromarray(arr.astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im)
    rnd = random.Random(7)
    for _ in range(90):
        x, y = rnd.randint(0, W), rnd.randint(330, 1250)
        r = rnd.choice([1, 1, 2, 2, 3])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(200, 205, 255))
    return im
BG = make_bg()

# ---------------- zaman dairesi, etiket, uyarı ----------------
def draw_chrome(img, t, total):
    d = ImageDraw.Draw(img)
    rrect(d, (260, 226, 820, 310), 20, YEL)
    T(img, 'SIFIRDAN EKONOMİ', 540, 268, 44, BLK, bold=True)
    cx, cy, R = 925, 268, 46
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(255, 255, 255), width=4)
    main_end = total - 0.5
    if t < main_end:
        p = t / main_end
        s = max((1 - p) ** 1.9, 0.07)
    else:
        s = lerp(0.07, 1.0, ease_out((t - main_end) / 0.5))
    r = R * s
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=YEL)
    T(img, 'Rakamlar örnektir. Yatırım tavsiyesi değildir.', 700, 1868, 27, (170, 175, 200), bold=False)

# ---------------- karakter (kız) ----------------
_sp = {}
def sprite(mouth, blink, arm):
    k = (mouth, blink, int(round(arm / 4.0)))
    if k in _sp: return _sp[k]
    S = 2
    im = Image.new('RGBA', (480 * S, 440 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def E(b, **kw): d.ellipse([c * 1 for c in b], **kw)
    skin = (246, 204, 166); ydk = (214, 158, 0); yel = (255, 205, 40); hair = (62, 36, 30)
    ox = 40  # sprite içinde x ofseti (2x uzayda 80)
    X = lambda x: (x + ox) * 1
    # yan örgüler / saç arkası
    E((X(255) - 0, 300, X(330), 470), fill=hair); E((X(550), 300, X(625), 470), fill=hair)
    E((X(268), 440, X(318), 490), fill=(255, 90, 140)); E((X(562), 440, X(612), 490), fill=(255, 90, 140))
    # kapüşon arkası
    E((X(290), 330, X(590), 640), fill=ydk)
    # gövde
    d.rounded_rectangle((X(215), 540, X(665), 900), radius=120, fill=yel)
    d.rounded_rectangle((X(340), 735, X(540), 835), radius=28, fill=(235, 180, 20))
    d.line((X(410), 540, X(400), 640), fill=(255, 255, 255), width=10)
    d.line((X(470), 540, X(480), 640), fill=(255, 255, 255), width=10)
    # sol kol (aşağıda)
    d.line((X(250), 610, X(205), 790), fill=yel, width=72, joint='curve')
    E((X(205) - 36, 790 - 10, X(205) + 36, 790 + 55), fill=skin)
    # boyun
    d.rectangle((X(405), 470, X(475), 560), fill=skin)
    # baş
    E((X(315), 195, X(565), 475), fill=skin)
    # saç: kâkül
    d.polygon([(X(312), 345), (X(325), 250), (X(380), 195), (X(440), 185), (X(500), 195), (X(555), 250), (X(568), 345),
               (X(530), 270), (X(480), 255), (X(440), 270), (X(400), 250), (X(350), 285)], fill=hair)
    E((X(330), 195, X(550), 300), fill=hair)
    d.polygon([(X(345), 285), (X(400), 235), (X(450), 285), (X(520), 240), (X(555), 300), (X(555), 330), (X(520), 290), (X(450), 310), (X(390), 300), (X(345), 335)], fill=skin)
    # topuz
    E((X(405), 120, X(475), 195), fill=hair); E((X(420), 175, X(460), 200), fill=(255, 90, 140))
    # yanak
    E((X(340), 395, X(385), 425), fill=(255, 150, 150)); E((X(495), 395, X(540), 425), fill=(255, 150, 150))
    # gözlük
    for gx in (385, 495):
        E((X(gx) - 52, 290, X(gx) + 52, 400), fill=(255, 255, 255), outline=(20, 20, 30), width=11)
        if blink:
            d.line((X(gx) - 22, 346, X(gx) + 22, 346), fill=(20, 20, 30), width=8)
        else:
            E((X(gx) - 14, 332, X(gx) + 14, 362), fill=(20, 20, 30))
            E((X(gx) - 6, 336, X(gx) + 2, 344), fill=(255, 255, 255))
    d.line((X(437), 345, X(443), 345), fill=(20, 20, 30), width=10)
    d.line((X(335), 255, X(425), 262), fill=hair, width=10); d.line((X(455), 262, X(545), 255), fill=hair, width=10)
    # ağız
    my = 440
    if mouth == 0:
        d.arc((X(405), my - 22, X(475), my + 22), 20, 160, fill=(150, 50, 60), width=8)
    else:
        h = (14, 30, 46)[mouth - 1]
        E((X(412), my - 6, X(468), my - 6 + h), fill=(120, 30, 45))
        if mouth >= 2: E((X(424), my + h - 22, X(456), my + h - 6), fill=(255, 120, 130))
    # sağ kol (işaret eden)
    sx, sy = X(630), 610
    a = math.radians(arm); L = 215
    ex, ey = sx + L * math.cos(a), sy - L * math.sin(a)
    d.line((sx, sy, ex, ey), fill=yel, width=72)
    E((sx - 36, sy - 36, sx + 36, sy + 36), fill=yel)
    E((ex - 38, ey - 38, ex + 38, ey + 38), fill=skin)
    fx, fy = ex + 46 * math.cos(a), ey - 46 * math.sin(a)
    d.line((ex, ey, fx, fy), fill=skin, width=26)
    E((fx - 13, fy - 13, fx + 13, fy + 13), fill=skin)
    im = im.resize((480, 440), Image.LANCZOS)
    _sp[k] = im
    return im

def draw_char(img, t, mouth_level, arm_target):
    blink = 1 if (t % 3.1) < 0.12 else 0
    arm = arm_target + 7 * math.sin(t * 5.0)
    sp = sprite(mouth_level, blink, arm)
    bob = int(6 * math.sin(t * 4.2))
    img.paste(sp, (10, 1470 + bob), sp)

# ---------------- sahneler ----------------
_static = {}
def static_of(name, fn):
    if name not in _static:
        im = BG.copy(); fn(ImageDraw.Draw(im), im); _static[name] = im
    return _static[name].copy()

def st_roof(d, im):
    rnd = random.Random(3)
    d.ellipse((780, 400, 990, 610), fill=(238, 238, 205)); d.ellipse((840, 470, 880, 510), fill=(215, 215, 180)); d.ellipse((900, 540, 935, 575), fill=(215, 215, 180))
    x = -20
    while x < W:
        w = rnd.randint(90, 170); h = rnd.randint(180, 460)
        d.rectangle((x, 1250 - h, x + w, 1250), fill=(18, 20, 48))
        for yy in range(1250 - h + 20, 1235, 36):
            for xx in range(x + 14, x + w - 20, 30):
                if rnd.random() < 0.45: d.rectangle((xx, yy, xx + 14, yy + 18), fill=(255, 214, 90))
        x += w + 8
    d.rectangle((0, 1250, W, 1330), fill=(46, 46, 78)); d.rectangle((0, 1250, W, 1262), fill=(90, 92, 140))
    d.rectangle((0, 1330, W, H), fill=(14, 14, 30))

def banknote(img, cx, cy, rot, s=1.0):
    b = Image.new('RGBA', (150, 84), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    bd.rounded_rectangle((0, 0, 149, 83), 10, fill=(60, 190, 110, 255), outline=(255, 255, 255, 255), width=4)
    bd.ellipse((52, 17, 98, 67), outline=(255, 255, 255, 255), width=5); bd.ellipse((8, 30, 24, 54), fill=(255, 255, 255, 255)); bd.ellipse((126, 30, 142, 54), fill=(255, 255, 255, 255))
    put(img, b, cx, cy, s, rot)

def an_roof(img, t, p, dur, final=False, tail=False):
    d = ImageDraw.Draw(img)
    for k in range(5):
        y = 1180 - ((t * 150 + k * 230) % 760)
        banknote(img, 120 + k * 210, y, 18 * math.sin(t * 2 + k) , 0.9)
    bounce = 1 + 0.03 * math.sin(t * 6)
    T(img, 'ZAM', 540, 600, 250, YEL, 14, bounce)
    T(img, 'GELDİ', 540, 840, 250, YEL, 14, bounce)
    if not final:
        k = ease_back((p - 0.38) / 0.18)
        T(img, 'ama', 380, 1040, 96, WHITE, 8, k)
        shake = 6 * math.sin(t * 40) * (1 if p > 0.55 else 0)
        T(img, 'HİSSETMİYORSUN?', 540 + shake, 1130, 82, RED, 8, ease_back((p - 0.52) / 0.2))
    else:
        a = 1.0 if p < 0.7 else 1 - (p - 0.7) / 0.3
        T(img, 'ama...', 540, 1060, 120, WHITE, 8, ease_back(p / 0.25), alpha=clamp(a))

def st_sea(d, im):
    d.ellipse((800, 400, 960, 560), fill=(238, 238, 205))
def an_sea(img, t, p, dur):
    d = ImageDraw.Draw(img)
    # balon
    r = lerp(60, 200, ease_out(p * 1.5))
    bx, by = 700, 800 - (r - 60) * 0.3
    d.line((bx, by + r, 690 + 12 * math.sin(t * 3), 1090), fill=(220, 220, 230), width=5)
    d.ellipse((bx - r, by - r, bx + r, by + r), fill=(235, 70, 80), outline=(255, 255, 255), width=6)
    d.polygon([(bx - 16, by + r - 4), (bx + 16, by + r - 4), (bx, by + r + 26)], fill=(235, 70, 80))
    d.ellipse((bx - r * .6, by - r * .65, bx - r * .3, by - r * .35), fill=(255, 150, 150))
    T(img, 'RAKAM', bx, by, int(36 + r * 0.38), WHITE, 7)
    # deniz
    for layer, col, off, amp in ((0, (24, 80, 150), 0, 16), (1, (36, 110, 190), 40, 14)):
        pts = [(x, 1060 + off + amp * math.sin(x / 70.0 + t * 2.4 + layer)) for x in range(0, W + 30, 30)]
        d.polygon(pts + [(W, 1330), (0, 1330)], fill=col)
        if layer == 0:
            wy = 1075 + 12 * math.sin(t * 2.0)
            d.ellipse((60, wy - 80, 520, wy + 90), fill=(86, 128, 178))
            d.polygon([(500, wy - 10), (610, wy - 100), (640, wy - 70), (565, wy + 10), (640, wy + 80), (610, wy + 100)], fill=(86, 128, 178))
            d.ellipse((140, wy - 20, 170, wy + 10), fill=(255, 255, 255)); d.ellipse((150, wy - 12, 164, wy + 2), fill=(10, 10, 20))
            d.arc((130, wy + 10, 260, wy + 70), 20, 150, fill=(40, 60, 100), width=6)
            for k in range(3):
                d.line((255, wy - 80, 255 + (k - 1) * 40, wy - 170 - 20 * math.sin(t * 6 + k)), fill=(190, 225, 255), width=7)
    # madeni para
    cs = 1 + 0.04 * math.sin(t * 5)
    d.ellipse((880 - 66 * cs, 1180 - 66 * cs, 880 + 66 * cs, 1180 + 66 * cs), fill=YEL, outline=(255, 255, 255), width=5)
    T(img, 'TL', 880, 1180, 54, BLK, 0)
    T(img, 'ALIM GÜCÜ', 880, 1268, 34, WHITE, 5)
    T(img, 'RAKAM BÜYÜR', 540, 410, 96, YEL, 8, ease_back(p / 0.25))
    T(img, 'alım gücü aynı', 540, 1360, 52, WHITE, 6, ease_back((p - 0.55) / 0.2))

def st_table(d, im):
    d.rectangle((0, 1250, W, H), fill=(14, 14, 30))
    d.rounded_rectangle((40, 1190, 1040, 1250), 16, fill=(120, 78, 46)); d.rectangle((40, 1190, 1040, 1202), fill=(160, 110, 66))
def an_table(img, t, p, dur, state):
    d = ImageDraw.Draw(img)
    # domino dalgası
    n = 14
    fallp = clamp((p - 0.15) / 0.8) if state == 0 else 1.0
    for i in range(n):
        x = 90 + i * 69
        th = 0.0
        loc = clamp(fallp * (n + 3) - i, 0, 3) / 3
        th = lerp(0, 78, ease_out(loc)) if state == 0 else 78
        cx, by = x, 1190
        w, h = 44, 150
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        def pt(px, py): return (cx + px * c + py * s, by + (-py) * c + px * s * 1.0 + 0) if False else (cx + px * c - (-py) * s, by - (-py) * c - px * s)
        pts = [pt(-w / 2, 0), pt(w / 2, 0), pt(w / 2, -h), pt(-w / 2, -h)]
        pts = [(cx + (px) * c + (-py) * s, by + (py) * c - (px) * s * 0) for (px, py) in [(-w/2, 0), (w/2, 0), (w/2, -h), (-w/2, -h)]]
        d.polygon(pts, fill=(245, 245, 250), outline=(30, 30, 50))
        mx = sum(q[0] for q in pts) / 4; my = sum(q[1] for q in pts) / 4
        d.ellipse((mx - 5, my - 5, mx + 5, my + 5), fill=(30, 30, 50))
    # kart
    pop = ease_back(p / 0.15) if state == 0 else 1.0
    cardw, cardh = 600, 400
    im = Image.new('RGBA', (cardw, cardh), (0, 0, 0, 0)); cd = ImageDraw.Draw(im)
    cd.rounded_rectangle((0, 0, cardw - 1, cardh - 1), 36, fill=(250, 250, 255, 255), outline=(255, 214, 10, 255), width=10)
    put(img, im, 540, 700, pop)
    T(img, 'MAAŞ', 540, 575, 70, (60, 60, 90), 0, pop)
    if state == 0:
        T(img, '100.000 TL', 540, 720, 104, (30, 30, 50), 0, pop)
        badge(img, d, 800, 520, '+%20', (40, 160, 90), 78, ease_back((p - 0.55) / 0.2), rot=-8)
    else:
        sc = ease_back(p / 0.3)
        T(img, '120.000 TL', 540, 720, 104, (20, 150, 80), 0, 1.0 + 0.0 * sc if sc >= 1 else lerp(0.8, 1.0, sc))
        badge(img, d, 800, 520, '+%20', (40, 160, 90), 78, 1.0, rot=-8)
        if 0.15 < p < 0.9: T(img, '+20.000', 540, 880 - 30 * ease_out((p - 0.15) / 0.5), 56, GRN, 6, alpha=1 - clamp((p - 0.6) / 0.3))

def st_moon(d, im):
    d.ellipse((880, 340, 1000, 460), fill=(60, 140, 220)); d.ellipse((900, 360, 950, 410), fill=(90, 190, 120)); d.ellipse((945, 410, 985, 450), fill=(90, 190, 120))
    d.ellipse((-300, 1090, 1400, 1900), fill=(150, 150, 165))
    for (x, y, rr) in ((200, 1180, 60), (820, 1150, 80), (560, 1300, 50), (940, 1290, 40), (380, 1090, 30)):
        d.ellipse((x - rr, y - rr * .45, x + rr, y + rr * .45), fill=(120, 120, 135), outline=(175, 175, 190), width=4)
    d.rectangle((0, 1400, W, H), fill=(14, 14, 30))
def an_moon(img, t, p, dur, state):
    d = ImageDraw.Draw(img)
    bob = 10 * math.sin(t * 3.0)
    cx, cy = 560, 1010 + bob
    # sepet
    d.polygon([(cx - 230, cy - 170), (cx + 230, cy - 170), (cx + 170, cy + 40), (cx - 170, cy + 40)], fill=(120, 130, 160), outline=(255, 255, 255))
    for k in range(1, 6):
        x = cx - 230 + k * 77; d.line((x, cy - 170, cx - 170 + k * 57, cy + 40), fill=(220, 225, 240), width=5)
    for k in range(1, 3):
        y = cy - 170 + k * 70; d.line((cx - 230 + k * 30, y, cx + 230 - k * 30, y), fill=(220, 225, 240), width=5)
    d.line((cx - 230, cy - 170, cx - 290, cy - 240), fill=(255, 255, 255), width=14); d.line((cx - 290, cy - 240, cx - 340, cy - 240), fill=(255, 255, 255), width=14)
    for wx in (cx - 110, cx + 110):
        d.ellipse((wx - 30, cy + 55, wx + 30, cy + 115), fill=(40, 40, 60), outline=(255, 255, 255), width=6)
    T(img, 'SEPET', cx, cy - 60, 76, WHITE, 8)
    # fiyatlar
    if state == 0:
        T(img, 'SEPETİN FİYATI', 540, 520, 64, YEL, 6, ease_back(p / 0.2))
        badge(img, d, 780, 650, '+%30', (210, 60, 70), 96, ease_back((p - 0.4) / 0.25), rot=7)
    else:
        T(img, '100.000 TL', 540, 470, 88, GREY, 6, ease_back(p / 0.2))
        a = ease_out(p / 0.25)
        d.line((540 - 250 * a, 470, 540 + 250 * a, 470), fill=RED, width=12)
        T(img, 'ŞİMDİ', 540, 550, 50, WHITE, 5, ease_back((p - 0.4) / 0.2))
        T(img, '130.000 TL', 540, 650, 112, RED, 8, ease_back((p - 0.45) / 0.25))

def st_stage(d, im):
    for (x0, c) in ((200, (44, 38, 100)), (880, (44, 38, 100))):
        d.polygon([(x0, 380), (x0 - 70, 380), (x0 - 330 if x0 < 500 else x0 + 330, 1250), (x0 + 330 if x0 < 500 else x0 - 330, 1250)], fill=c)
    d.rectangle((0, 1250, W, 1330), fill=(80, 40, 110)); d.rectangle((0, 1250, W, 1262), fill=(255, 100, 200))
    d.rectangle((0, 1330, W, H), fill=(14, 14, 30))
def an_stage(img, t, p, dur):
    d = ImageDraw.Draw(img)
    px, py = 540, 760
    d.rectangle((px - 22, py, px + 22, 1250), fill=(200, 200, 215)); d.rectangle((px - 130, 1230, px + 130, 1260), fill=(160, 160, 180))
    ang = lerp(0, 11, ease_out((p - 0.35) / 0.2))
    ang += (2.2 * math.sin(t * 9) * (1 - clamp((p - 0.35) / 0.35))) if p > 0.35 else 0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    L = 300
    lx, ly = px - L * ca, py - L * sa
    rx, ry = px + L * ca, py + L * sa
    d.line((lx, ly, rx, ry), fill=(240, 220, 120), width=22)
    d.ellipse((px - 30, py - 30, px + 30, py + 30), fill=YEL, outline=(255, 255, 255), width=5)
    for (ex, ey, lab, sub, col) in ((lx, ly, '120.000', 'MAAŞ', GRN), (rx, ry, '130.000', 'SEPET', RED)):
        d.line((ex - 90, ey, ex, ey + 150), fill=(220, 220, 235), width=5); d.line((ex + 90, ey, ex, ey + 150), fill=(220, 220, 235), width=5)
        d.pieslice((ex - 130, ey + 80, ex + 130, ey + 230), 0, 180, fill=(230, 230, 245), outline=(255, 255, 255))
        k = ease_back((p - 0.05) / 0.2) if col == GRN else ease_back((p - 0.2) / 0.2)
        T(img, lab, ex, ey - 80, 70, col, 6, k)
        T(img, sub, ex, ey + 190, 34, (50, 50, 80), 0, k)
    k = ease_back((p - 0.68) / 0.18)
    T(img, '120.000 < 130.000', 540, 470, 78, YEL, 7, k)
    T(img, 'GERİLEDİN', 540, 1130 - 0, 0 + 90, RED, 8, ease_back((p - 0.8) / 0.15), rot=-4)

def st_park(d, im):
    d.rectangle((0, 1250, W, 1330), fill=(40, 70, 90)); d.rectangle((0, 1330, W, H), fill=(14, 14, 30))
def an_park(img, t, p, dur):
    d = ImageDraw.Draw(img)
    cx, cy, R = 540, 800, 330
    d.rectangle((cx - 16, cy, cx + 16, 1250), fill=(70, 74, 110))
    ang0 = t * 25
    cols = [(255, 90, 140), (255, 214, 10), (70, 200, 255), (150, 255, 150)]
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(110, 115, 160), width=8)
    for k in range(8):
        a = math.radians(ang0 + k * 45)
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        d.line((cx, cy, x, y), fill=(110, 115, 160), width=5)
        d.rounded_rectangle((x - 30, y - 8, x + 30, y + 46), 10, fill=cols[k % 4])
    # RAKAM büyür
    s = lerp(0.75, 1.3, ease_out(p / 0.55))
    T(img, 'RAKAM', 300, 760, 92, WHITE, 8, s)
    arrow(d, 300, 640 - 60 * (s - 0.75), 60 * s, True, GRN)
    # CEP küçülür
    s2 = lerp(1.2, 0.5, ease_out((p - 0.25) / 0.55))
    wc, wy = 800, 1010
    w, h = 220 * s2, 150 * s2
    d.rounded_rectangle((wc - w / 2, wy - h / 2, wc + w / 2, wy + h / 2), 18 * s2, fill=(150, 100, 60), outline=(255, 255, 255), width=5)
    d.rounded_rectangle((wc - w / 2, wy - h / 2, wc + w / 2, wy - h / 2 + 50 * s2), 18 * s2, fill=(110, 70, 40))
    d.ellipse((wc + w / 2 - 50 * s2, wy - 14 * s2, wc + w / 2 - 20 * s2, wy + 16 * s2), fill=YEL)
    T(img, 'CEBİN', 800, 880 - 60 * 0, 84, WHITE, 8, lerp(1.1, 0.8, ease_out((p - 0.25) / 0.5)))
    arrow(d, 800, 760 + 60 * (1.2 - s2) * 0.5, 44, False, RED)

def st_send(d, im):
    d.ellipse((760, 420, 960, 620), fill=(238, 238, 205))
    d.rectangle((0, 1250, W, H), fill=(14, 14, 30))
def an_send(img, t, p, dur):
    d = ImageDraw.Draw(img)
    T(img, 'ARKADAŞINA', 540, 560, 112, YEL, 10, ease_back(p / 0.2) * (1 + 0.025 * math.sin(t * 8)))
    T(img, 'GÖNDER', 540, 720, 148, WHITE, 10, ease_back((p - 0.1) / 0.2) * (1 + 0.025 * math.sin(t * 8 + 1)))
    u = ease_io(p)
    for k in range(14):
        uu = clamp(u - k * 0.028)
        x = lerp(-140, W + 140, uu); y = 1010 - 230 * math.sin(uu * math.pi) - 40 * math.sin(uu * 9)
        rr = max(2, 14 - k)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(200, 210, 255))
    x = lerp(-140, W + 140, u); y = 1010 - 230 * math.sin(u * math.pi) - 40 * math.sin(u * 9)
    dy = -230 * math.pi * math.cos(u * math.pi) * (1 / (W + 280)) - 40 * 9 * math.cos(u * 9) / (W + 280) * 1
    rot = -math.degrees(math.atan(dy * 0.9))
    plane = Image.new('RGBA', (260, 150), (0, 0, 0, 0)); pd = ImageDraw.Draw(plane)
    pd.polygon([(250, 75), (10, 8), (80, 75), (10, 142)], fill=(255, 255, 255, 255), outline=(190, 200, 230, 255))
    pd.polygon([(250, 75), (80, 75), (110, 130)], fill=(205, 215, 245, 255))
    pd.line([(250, 75), (80, 75)], fill=(160, 170, 210, 255), width=3)
    put(img, plane, x, y, 1.0, rot)
    kk = ease_back((p - 0.6) / 0.2)
    badge(img, d, 540, 1170, 'o da bilsin', (60, 110, 230), 56, kk)

# ---------------- sahne tablosu ----------------
SCENES = [
    ('roof', st_roof, lambda img, t, p, dur: an_roof(img, t, p, dur)),
    ('sea', st_sea, an_sea),
    ('table', st_table, lambda img, t, p, dur: an_table(img, t, p, dur, 0)),
    ('table', st_table, lambda img, t, p, dur: an_table(img, t, p, dur, 1)),
    ('moon', st_moon, lambda img, t, p, dur: an_moon(img, t, p, dur, 0)),
    ('moon', st_moon, lambda img, t, p, dur: an_moon(img, t, p, dur, 1)),
    ('stage', st_stage, an_stage),
    ('park', st_park, an_park),
    ('send', st_send, an_send),
    ('roof', st_roof, lambda img, t, p, dur: an_roof(img, t, p, dur, final=True)),
]
ARM = [35, 50, 30, 30, 40, 35, 45, 35, 30, 30]

# ---------------- altyazı ----------------
SEGS = [
    ["*Zam geldi*...", "ama neden", "*hissetmiyorsun?*"],
    ["Çünkü zam", "*rakamı* büyütür,", "alım gücünü", "*değil.*"],
    ["Diyelim maaşın", "*yüz bin lira,*", "zam", "*yüzde yirmi.*"],
    ["Yeni maaş", "*yüz yirmi bin.*"],
    ["Ama sepetin fiyatı", "*yüzde otuz*", "arttı."],
    ["Eskiden *yüz bine*", "aldığın sepet,", "şimdi", "*yüz otuz bin.*"],
    ["Yani *yüz yirmi bin,*", "*yüz otuz binin*", "altında kalıyor."],
    ["*Rakam* büyüdü,", "*cebin* küçüldü."],
    ["Zamdan memnun", "*arkadaşına gönder,*", "o da bilsin."],
]
def parse(ch):
    parts = ch.split('*'); return [(s, i % 2 == 1) for i, s in enumerate(parts) if s]
def plain(ch): return ch.replace('*', '')

def chunk_times(tl):
    out = []
    for i, chunks in enumerate(SEGS):
        act = tl['sentences'][i]
        tot = sum(b - a for a, b in act)
        lens = [len(plain(c)) for c in chunks]; L = sum(lens)
        def at(frac):
            x = frac * tot
            for a, b in act:
                if x <= b - a: return a + x
                x -= b - a
            return act[-1][1]
        cum = 0
        for c, n in zip(chunks, lens):
            s0 = at(cum / L); s1 = at((cum + n) / L)
            out.append((s0, s1, c)); cum += n
    # her parçanın bitişini bir sonrakinin başına kadar uzat (aynı cümlede)
    res = []
    for k, (s0, s1, c) in enumerate(out):
        nxt = out[k + 1][0] if k + 1 < len(out) else s1 + 0.1
        res.append((s0, min(max(s1 + 0.12, s1), nxt), c))
    return res

def draw_sub(img, text):
    toks = parse(text)
    f = F(52, True)
    widths = [f.getlength(s) for s, _ in toks]
    total = sum(widths)
    x = 540 - total / 2
    d = ImageDraw.Draw(img)
    for (s, key), w in zip(toks, widths):
        d.text((x, 1430), s, font=f, fill=YEL if key else WHITE, anchor='lm', stroke_width=7, stroke_fill=(0, 0, 0))
        x += w

def srt_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'

# ---------------- ağız (ses zarfı) ----------------
def mouth_env(wav_path, nframes):
    with wave.open(wav_path) as w:
        sr = w.getframerate(); data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
    hop = sr // FPS
    n = min(nframes, len(data) // hop)
    rms = np.array([np.sqrt(np.mean(data[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(n)])
    ref = np.percentile(rms, 92) + 1e-6
    lv = np.clip(rms / ref, 0, 1.2)
    lv = np.convolve(lv, [0.25, 0.5, 0.25], mode='same')
    m = np.zeros(nframes, dtype=int)
    for i in range(n):
        v = lv[i]
        m[i] = 0 if v < 0.12 else 1 if v < 0.38 else 2 if v < 0.7 else 3
    return m

# ---------------- ses efektleri ----------------
SR = 44100
def whoosh(dur=0.35):
    n = int(SR * dur); rnd = np.random.RandomState(1); x = rnd.randn(n).astype(np.float32)
    y = np.zeros(n, dtype=np.float32); lp = 0.0
    for i in range(n):
        a = 0.02 + 0.5 * math.sin(math.pi * i / n) ** 2
        lp += a * (x[i] - lp); y[i] = lp
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return y * env * 1.8
def pop(f0=700, dur=0.12):
    n = int(SR * dur); t = np.arange(n) / SR
    f = f0 * np.exp(-t * 18); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 28)).astype(np.float32)
def tik(dur=0.05):
    n = int(SR * dur); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 90)).astype(np.float32)
def kasa():
    n = int(SR * 0.7); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 7) + 0.7 * np.sin(2 * np.pi * 1980 * (t - 0.09).clip(0)) * np.exp(-(t - 0.09).clip(0) * 7) * (t > 0.09)
    y += 0.4 * np.sin(2 * np.pi * 2640 * t) * np.exp(-t * 12)
    return y.astype(np.float32) * 0.8
def thud():
    n = int(SR * 0.25); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18)).astype(np.float32) * 1.4
def psst(dur=0.3):
    n = int(SR * dur); rnd = np.random.RandomState(2); x = rnd.randn(n).astype(np.float32)
    x = np.diff(x, prepend=0)
    return x * np.exp(-np.linspace(0, 1, n) * 5) * 0.5

def build_sfx(bounds, total):
    n = int(total * SR) + SR; y = np.zeros(n, dtype=np.float32)
    ev = []
    for i, b in enumerate(bounds[:-1]):
        ev.append((max(0, b - 0.12), whoosh(), 0.5))
        ev.append((b + 0.12, pop(), 0.5))
    ev.append((bounds[3] + 0.18, kasa(), 0.5))
    ev.append((bounds[2] + (bounds[3] - bounds[2]) * 0.55, tik(), 0.6))
    ev.append((bounds[5] + 1.3, tik(), 0.6))
    ev.append((bounds[6] + (bounds[7] - bounds[6]) * 0.35, thud(), 0.7))
    ev.append((bounds[6] + (bounds[7] - bounds[6]) * 0.7, pop(500), 0.5))
    ev.append((bounds[7] + (bounds[8] - bounds[7]) * 0.5, psst(), 0.6))
    ev.append((bounds[8] + 0.6, pop(900), 0.5))
    for t0, s, g in ev:
        i = int(t0 * SR)
        if i < n: y[i:i + len(s)] += (s[:max(0, n - i)] * g)
    return y

def write_wav(path, arr):
    pcm = (np.clip(arr, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

# ---------------- kare ----------------
def scene_at(t, bounds):
    i = bisect.bisect_right(bounds, t) - 1
    return min(max(i, 0), len(bounds) - 2)

def render_frame(t, st, with_subs):
    bounds, total, chunks, menv = st['bounds'], st['total'], st['chunks'], st['menv']
    i = scene_at(t, bounds)
    name, sf, af = SCENES[i]
    img = static_of(name, sf)
    t0, t1 = bounds[i], bounds[i + 1]
    dur = t1 - t0; tl = t - t0; p = clamp(tl / dur)
    af(img, tl, p, dur)
    fi = int(t * FPS)
    ml = int(menv[min(fi, len(menv) - 1)]) if i < len(SEGS) else 0
    draw_char(img, t, ml, ARM[i])
    draw_chrome(img, t, total)
    if not with_subs:
        return img
    sub = img.copy()
    for s0, s1, c in chunks:
        if s0 - 0.02 <= t < s1 + 0.0:
            draw_sub(sub, c); break
    return sub

def main():
    tlpath, wavpath, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    tl = json.load(open(tlpath))
    bounds = tl['bounds'] + [tl['bounds'][-1] + TAIL]
    total = bounds[-1]
    nframes = int(round(total * FPS))
    menv = mouth_env(wavpath, nframes)
    chunks = chunk_times(tl)
    st = dict(bounds=bounds, total=total, chunks=chunks, menv=menv)
    if '--frames' in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        for t in ts:
            render_frame(t, st, True).save(f'{outdir}/f_{t:05.2f}.png')
        print('kareler yazildi'); return
    # srt
    with open(f'{outdir}/zam_geldi.srt', 'w', encoding='utf-8') as f:
        for k, (s0, s1, c) in enumerate(chunks, 1):
            f.write(f'{k}\n{srt_time(s0)} --> {srt_time(s1)}\n{plain(c)}\n\n')
    # sfx
    sfx = build_sfx(bounds, total)
    write_wav(f'{outdir}/zam_geldi_sfx.wav', sfx)
    # ffmpeg boru hatları
    def enc(path):
        return subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                                 '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                                 '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    pa = enc(f'{outdir}/_v_sub.mp4'); pb = enc(f'{outdir}/_v_clean.mp4')
    for fi in range(nframes):
        t = fi / FPS
        clean = render_frame(t, st, False)
        # altyazılı kare: render_frame(…, True) clean'i yeniden üretmesin diye altyazıyı üstüne çiz
        sub = clean.copy()
        for s0, s1, c in chunks:
            if s0 - 0.02 <= t < s1:
                draw_sub(sub, c); break
        pa.stdin.write(sub.tobytes()); pb.stdin.write(clean.tobytes())
        if fi % 150 == 0: print('kare', fi, '/', nframes, flush=True)
    pa.stdin.close(); pb.stdin.close(); pa.wait(); pb.wait()
    print('video kareleri tamam, toplam sn', round(total, 2))

if __name__ == '__main__':
    main()
