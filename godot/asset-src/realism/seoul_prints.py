"""Everything printed, written or lit in Suho's room, and the city outside his window, drawn from scratch.
    /opt/bpyenv/bin/python asset-src/realism/seoul_prints.py   -> assets/textures/seoul/prints.webp, city.webp and asset-src/realism/seoul_cells.json"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "../../assets/textures/seoul"); os.makedirs(OUT, exist_ok=True)
INTER, KO = "/usr/share/fonts/opentype/inter/Inter-%s.otf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
F = lambda s, w="Regular": ImageFont.truetype(INTER % w, s)
K = lambda s: ImageFont.truetype(KO, s)
W, H = 2048, 1024
A = Image.new("RGB", (W, H), (120, 116, 108)); CELLS = {}

def cell(name, x, y, w, h, bg=(240, 236, 226)):
    im = Image.new("RGB", (w, h), bg); CELLS[name] = [x, y, w, h]; return im, ImageDraw.Draw(im)
def put(name, im): x, y, w, h = CELLS[name]; A.paste(im, (x, y))
def paper(im, dirt=6, seed=1):
    a = np.asarray(im).astype(float); r = np.random.default_rng(seed); n = r.normal(0, 1, (a.shape[0] // 4 + 1, a.shape[1] // 4 + 1)); n = np.asarray(Image.fromarray(((n * 30) + 128).clip(0, 255).astype(np.uint8)).resize((a.shape[1], a.shape[0]), Image.BICUBIC)).astype(float) - 128; return Image.fromarray((a + (n / 30 * dirt)[..., None]).clip(0, 255).astype(np.uint8))
def mid(d, x, y, t, f, c): w = d.textlength(t, font=f); d.text((x - w / 2, y), t, font=f, fill=c)

# --- the monitor: tonight's lecture notes beside a drawing of a wall holding back wet clay
im, d = cell("screen", 0, 0, 1024, 600, (30, 33, 40)); d.rectangle((0, 0, 1024, 26), fill=(44, 48, 58)); [d.ellipse((10 + i * 18, 8, 20 + i * 18, 18), fill=c) for i, c in enumerate(((236, 98, 86), (240, 190, 80), (96, 196, 96)))]
d.text((80, 5), "Soil Mechanics II   ch. 7  Consolidation.pdf", font=F(14), fill=(190, 196, 206)); d.rectangle((0, 26, 470, 600), fill=(246, 245, 240)); x = 34
d.text((x, 48), "7.3  Consolidation of saturated clay", font=F(20, "Bold"), fill=(28, 32, 40)); rows = ["When a load is placed on saturated clay, the water in", "the pores carries it first. Only as the water drains", "away does the soil itself take up the load and settle.", "", "Terzaghi (1925):"]
for i, t in enumerate(rows): d.text((x, 86 + i * 22), t, font=F(14), fill=(52, 56, 64))
d.text((x + 60, 200), "∂u / ∂t  =  c", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22), fill=(20, 24, 34)); d.text((x + 206, 214), "v", font=F(13), fill=(20, 24, 34)); d.text((x + 222, 200), "· ∂²u / ∂z²", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22), fill=(20, 24, 34))
g = (x + 20, 262, 420, 470); d.rectangle(g, outline=(150, 154, 160)); [d.line((g[0], g[1] + i * 26, g[2], g[1] + i * 26), fill=(222, 224, 226)) for i in range(1, 8)]; [d.line((g[0] + i * 52, g[1], g[0] + i * 52, g[3]), fill=(222, 224, 226)) for i in range(1, 7)]
for k, c in ((1, (200, 70, 60)), (2.2, (50, 100, 190)), (4.5, (60, 140, 90))): d.line([(g[0] + i * 3.66, g[1] + 14 + 176 * (1 - math.exp(-k * i / 100 * 1.6))) for i in range(100)], fill=c, width=3)
d.text((g[0] + 4, g[3] + 6), "time  (log)                       Fig. 7.4   settlement of three clays", font=F(12), fill=(96, 100, 108)); d.rectangle((x - 4, 510, 446, 534), fill=(255, 240, 130)); d.text((x, 513), "Exam: know which way the water leaves.", font=F(14, "SemiBold"), fill=(40, 44, 40)); [d.text((x, 546 + i * 20), t, font=F(14), fill=(52, 56, 64)) for i, t in enumerate(("Halving the drainage path makes settlement four times", "faster. This is why sand drains are worth their cost."))]
o = 486; d.rectangle((470, 26, 1024, 600), fill=(24, 28, 36)); [d.line((q, 60, q, 560), fill=(34, 40, 50)) for q in range(o, 1010, 20)]; [d.line((o, q, 1010, q), fill=(34, 40, 50)) for q in range(60, 560, 20)]
soil = [(o + 10, 210), (o + 300, 210), (o + 300, 470), (o + 10, 470)]; d.polygon(soil, fill=(66, 54, 40)); random.seed(3)
for i in range(230): a, b = random.randint(o + 14, o + 292), random.randint(216, 464); d.line((a, b, a + 7, b - 5), fill=(98, 82, 60))
d.line([(o + 10, 210), (o + 300, 210)], fill=(232, 232, 236), width=2); d.line([(o + 10, 330), (o + 296, 338)], fill=(90, 180, 250), width=2); d.polygon([(o + 300, 180), (o + 322, 180), (o + 340, 470), (o + 400, 470), (o + 400, 500), (o + 236, 500), (o + 236, 470), (o + 300, 470)], fill=(120, 126, 136), outline=(236, 236, 240)); [d.line((o + 306, 190 + i * 30, o + 326 + i * 1, 190 + i * 30), fill=(230, 96, 80), width=2) for i in range(9)]
d.line((o + 440, 180, o + 440, 500), fill=(240, 210, 90)); [d.line((o + 434, q, o + 446, q), fill=(240, 210, 90)) for q in (180, 470, 500)]; d.text((o + 450, 316), "6.40", font=F(16), fill=(240, 210, 90)); d.text((o + 450, 476), "0.60", font=F(14), fill=(240, 210, 90)); [d.line((o + 180, q, o + 288, q + 26), fill=(250, 120, 100), width=2) or d.polygon([(o + 294, q + 27), (o + 282, q + 18), (o + 280, q + 29)], fill=(250, 120, 100)) for q in (260, 320, 380, 430)]
d.text((o + 14, 40), "retaining wall, section B-B", font=F(15), fill=(170, 178, 190)); d.rectangle((o + 330, 530, 1016, 592), outline=(120, 128, 140)); d.text((o + 338, 536), "KIM S.H.   studio 3", font=F(13), fill=(190, 196, 206)); d.text((o + 338, 556), "resubmit by FRI", font=F(13, "Bold"), fill=(250, 130, 110)); d.rectangle((0, 578, 1024, 600), fill=(20, 22, 28)); d.text((960, 581), "02:41", font=F(13), fill=(210, 214, 220)); put("screen", im)

# --- on the walls
im, d = cell("calendar", 1032, 0, 260, 340); d.rectangle((0, 0, 260, 96), fill=(66, 92, 112)); [d.polygon([(a, 96), (a + b, 96 - c), (a + 2 * b, 96)], fill=q) for a, b, c, q in ((-20, 70, 58, (92, 120, 136)), (60, 90, 72, (112, 138, 150)), (150, 80, 50, (92, 120, 136)))]; mid(d, 130, 102, "DECEMBER", F(24, "Bold"), (48, 48, 52)); [d.text((14 + i * 34, 136), t, font=F(13, "Bold"), fill=(190, 60, 50) if i == 0 else (90, 90, 96)) for i, t in enumerate("SMTWTFS")]
for n in range(1, 32): i = n + 1; c, r = i % 7, i // 7; d.text((12 + c * 34, 160 + r * 30), str(n), font=F(16), fill=(190, 60, 50) if c == 0 else (60, 60, 66)); (d.line((8 + c * 34, 158 + r * 30, 34 + c * 34, 180 + r * 30), fill=(120, 120, 128), width=2) if n < 14 else None)
d.ellipse((2 + 1 * 34, 156 + 60, 40 + 34, 188 + 60), outline=(206, 40, 34), width=3); d.text((80, 228), "", font=F(12), fill=0); d.line((66, 246, 96, 318), fill=(206, 40, 34), width=2); d.text((52, 316), "EXAM 9:00  / rent!!", font=F(17, "SemiBold"), fill=(206, 40, 34)); put("calendar", paper(im, 3))
im, d = cell("notice", 1300, 0, 300, 400, (196, 38, 32)); d.rectangle((14, 14, 286, 386), outline=(255, 236, 226), width=3); mid(d, 150, 34, "NOTICE", F(50, "Black"), (255, 240, 232)); mid(d, 150, 118, "RENT OVERDUE", F(30, "Bold"), (255, 240, 232)); mid(d, 150, 160, "room 407", F(24), (255, 226, 214)); d.line((40, 204, 260, 204), fill=(255, 220, 208), width=2); mid(d, 150, 220, "PAY WITHIN", F(26, "SemiBold"), (255, 240, 232)); mid(d, 150, 252, "3 DAYS", F(46, "Black"), (255, 240, 232)); mid(d, 150, 332, "the management", F(20, "Italic"), (255, 220, 208)); im = paper(im, 5, 4); a = np.asarray(im).astype(float)
for q, h in ((133, 9), (266, -8)): a[q - 1:q + 1] *= .82; a[q + 1:q + 14] *= 1 + h / 100
put("notice", Image.fromarray(a.clip(0, 255).astype(np.uint8)))
im, d = cell("poster", 1608, 0, 420, 560, (206, 200, 182)); d.rectangle((14, 14, 406, 546), fill=(28, 50, 78)); mid(d, 210, 30, "BRIDGES", F(52, "Black"), (236, 226, 200)); mid(d, 210, 92, "how each one carries its load", F(18), (190, 198, 204)); c = (236, 226, 200)
for i, (n, k) in enumerate((("beam", 0), ("truss", 1), ("arch", 2), ("cable-stayed", 3), ("suspension", 4))):
    y = 186 + i * 74; x0, x1 = 40, 380; d.line((x0, y, x1, y), fill=c, width=4); [d.line((q, y, q, y + 26), fill=c, width=6) for q in ((x0 + 10, x1 - 10) if k in (1, 2) else (x0 + 80, x1 - 80))]
    if k == 0: [d.line((q, y, q, y + 26), fill=c, width=6) for q in (210,)]
    if k == 1: d.line((x0 + 20, y - 26, x1 - 20, y - 26), fill=c, width=3); [d.line((x0 + 20 * j, y, x0 + 20 * (j + 1), y - 26) if j % 2 == 0 else (x0 + 20 * j, y - 26, x0 + 20 * (j + 1), y), fill=c, width=2) for j in range(17)]
    if k == 2: d.arc((x0 + 10, y - 34, x1 - 10, y + 60), 180, 360, fill=c, width=5); [d.line((q, y, q, y - 34 * math.sqrt(max(0, 1 - ((q - 210) / 160) ** 2)) + 4), fill=c, width=2) for q in range(70, 360, 20)]
    if k == 3: [d.line((q, y + 26, q, y - 42), fill=c, width=6) or [d.line((q, y - 40 + j * 5, q + s * (22 + j * 12) * 1, y), fill=c, width=2) for j in range(6) for s in (-1, 1)] for q in (120, 300)]
    if k == 4: [d.line((q, y + 26, q, y - 40), fill=c, width=6) for q in (120, 300)]; d.line([(q, y - 40 + 34 * (1 - ((q - 210) / 90) ** 2)) for q in range(120, 301, 4)], fill=c, width=3); d.line((40, y - 2, 120, y - 40), fill=c, width=3); d.line((300, y - 40, 380, y - 2), fill=c, width=3); [d.line((q, y, q, y - 40 + 34 * (1 - ((q - 210) / 90) ** 2)), fill=c, width=1) for q in range(130, 300, 12)]
    d.text((40, y + 28), n, font=F(15), fill=(160, 172, 184))
put("poster", paper(im, 5, 7))

# --- on the desk
def notes(name, x, y, seed, w=300, h=424):
    im, d = cell(name, x, y, w, h, (244, 242, 234)); random.seed(seed); [d.line((0, q, w, q), fill=(206, 216, 226)) for q in range(34, h, 19)]; d.line((36, 0, 36, h), fill=(230, 170, 166)); ink = (44, 56, 110); y0 = 20
    lines = ["Q = k i A", "σ' = σ - u", "Cv = 0.8 m²/yr ?", "H = 4.2  →  t90 = 18.7 yr", "WRONG. two-way drainage!!", "H = 2.1  →  t90 = 4.7 yr", "", "settlement 212 mm", "", "eat something", "library fine 3,200", "tutoring Sat 2pm", "site 5:40 gate B"]
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", 15) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf") else ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15); random.shuffle(lines) if seed % 2 else None
    for i, t in enumerate(lines): d.text((44 + random.randint(0, 6), y0 + i * 19), t, font=f, fill=ink if "WRONG" not in t else (200, 40, 40))
    q = h - 120; d.polygon([(60, q + 90), (150, q + 90), (150, q), (166, q), (176, q + 90), (240, q + 90), (240, q + 102), (60, q + 102)], outline=ink); [d.line((70 + i * 10, q + 88, 80 + i * 10, q + 70), fill=ink) for i in range(7)]; d.line((100, q + 20, 146, q + 40), fill=(200, 40, 40), width=2); put(name, paper(im, 3, seed))
notes("notes_a", 0, 600, 2); notes("notes_b", 304, 600, 5)
im, d = cell("keys", 608, 604, 660, 220, (30, 31, 34)); rows = ["`1234567890-=<", "\tQWERTYUIOP[]\\", "^ASDFGHJKL;'\n", "_ZXCVBNM,./_", "    "]
for r, t in enumerate(rows):
    n = len(t); x = 8; total = 644; ws = [1.0] * n
    if r == 0: ws[-1] = 1.9
    if r == 1: ws[0] = 1.45; ws[-1] = 1.45
    if r == 2: ws[0] = 1.7; ws[-1] = 2.2
    if r == 3: ws[0] = 2.2; ws[-1] = 2.6
    if r == 4: ws = [2.4, 1.4, 7.6, 3.4]
    u = total / sum(ws)
    for ch, q in zip(t, ws): w_ = u * q; y = 6 + r * 42; d.rounded_rectangle((x + 2, y + 2, x + w_ - 2, y + 38), 5, fill=(52, 54, 58)); d.rounded_rectangle((x + 5, y + 3, x + w_ - 5, y + 33), 5, fill=(64, 66, 71)); (d.text((x + 10, y + 5), ch, font=F(15, "Medium"), fill=(206, 208, 212)) if ch.strip() and ch not in "<^_" else None); (d.text((x + w_ - 24, y + 14), "ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ"[rows[1].find(ch) - 1], font=K(13), fill=(150, 186, 150)) if r == 1 and 0 < rows[1].find(ch) < 11 else None); x += w_
put("keys", im)
def wrap(name, x, y, w, h, bg, big, small, c, band=None, fk=None):
    im, d = cell(name, x, y, w, h, bg); (d.rectangle((0, h * .30, w, h * .72), fill=band) if band else None)
    fit = lambda t, s: next(F(q, "Black") for q in range(s, 5, -1) if d.textlength(t, font=F(q, "Black")) < w * .42)
    for k in range(2): mid(d, w * (.25 + .5 * k), h * .35, big, fk or fit(big, int(h * .24)), c); mid(d, w * (.25 + .5 * k), h * .77, small, fit(small, int(h * .085)), c)
    put(name, im)
wrap("noodles", 608, 830, 400, 190, (196, 40, 30), "매운맛", "HOT & SPICY   NOODLE CUP", (255, 238, 196), (150, 22, 20), K(50)); wrap("can_a", 1012, 830, 250, 190, (30, 92, 170), "VOLT", "ENERGY DRINK 250 ml", (240, 246, 250), (18, 60, 126)); wrap("can_b", 1266, 830, 250, 190, (176, 184, 190), "NIGHT", "SHIFT COFFEE", (60, 40, 30), (206, 212, 214))
for i, (t, c, k) in enumerate((("SOIL MECHANICS", (140, 47, 47), "3rd ed."), ("STRUCTURAL ANALYSIS", (44, 70, 116), "II"), ("HYDRAULICS", (44, 100, 76), ""), ("SURVEYING", (128, 106, 46), "field book"), ("CONCRETE", (92, 92, 96), "design"), ("STEEL", (60, 58, 72), ""))):
    im, d = cell("spine_%d" % i, 1276, 420 + i * 62, 320, 58, c); d.line((14, 0, 14, 58), fill=tuple(int(q * .7) for q in c), width=4); d.line((300, 0, 300, 58), fill=tuple(int(q * .7) for q in c), width=4); d.text((28, 15), t, font=F(22, "Bold"), fill=(236, 230, 212)); d.text((300 - 8 - d.textlength(k, font=F(14)), 22), k, font=F(14), fill=(214, 206, 186)); put("spine_%d" % i, paper(im, 5, i))
for i, (c, t) in enumerate((((246, 226, 110), ["RENT", "31st!"]), ((244, 170, 194), ["call", "tutoring", "mum X"]), ((246, 226, 110), ["7.3", "p.214"]))): im, d = cell("sticky_%d" % i, 1032 + i * 82, 344, 78, 78, c); [d.text((8, 8 + j * 21), q, font=F(17, "Italic"), fill=(52, 50, 60)) for j, q in enumerate(t)]; put("sticky_%d" % i, im)
im, d = cell("lock", 1032, 428, 110, 170, (24, 25, 28)); [mid(d, 26 + (n % 3) * 29, 26 + (n // 3) * 32, t, F(18, "Medium"), (126, 176, 220)) for n, t in enumerate("123456789*0#")]; put("lock", im)
im, d = cell("cooker", 1148, 428, 122, 90, (56, 58, 62)); d.rounded_rectangle((30, 10, 92, 40), 4, fill=(120, 60, 30)); mid(d, 61, 14, "11:20", F(17, "Bold"), (255, 190, 110)); [d.rounded_rectangle((10 + i * 36, 50, 40 + i * 36, 76), 6, fill=(96, 98, 104)) for i in range(3)]; put("cooker", im)
im, d = cell("box", 1608, 564, 200, 200, (176, 140, 98)); d.rectangle((0, 88, 200, 112), fill=(196, 166, 120)); d.text((20, 126), "BOOKS / winter", font=F(20, "Bold"), fill=(60, 46, 34)); d.text((130, 20), "↑↑", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34), fill=(90, 66, 44)); put("box", paper(im, 5, 9))
im, d = cell("socket", 1148, 524, 122, 74, (232, 230, 222)); [d.ellipse((10 + i * 56, 14, 54 + i * 56, 58), outline=(170, 168, 160), width=3) or [d.ellipse((22 + i * 56 + s * 14, 32, 28 + i * 56 + s * 14, 38), fill=(40, 40, 40)) for s in (0, 1)] for i in range(2)]; put("socket", im)
A.save(os.path.join(OUT, "prints.png")); json.dump(CELLS, open(os.path.join(HERE, "seoul_cells.json"), "w"))

# --- the city at a quarter to three, in the rain: hills, blocks of flats, rooftops, a red cross or two
W, H = 1280, 1010; r = np.random.default_rng(11); yy = np.linspace(0, 1, H)[:, None]; sky = np.stack([.020 + .085 * yy ** 2.2, .024 + .062 * yy ** 2.2, .046 + .070 * yy ** 2], 2) * np.ones((H, W, 1)); C = sky.copy(); xx = np.linspace(0, 1, W)[None]
hill = .56 - .16 * np.exp(-((xx - .30) / .17) ** 2) - .05 * np.exp(-((xx - .78) / .2) ** 2) + .006 * np.sin(xx * 60) + .004 * np.sin(xx * 131); m = yy > hill; C[m] = (sky * .42 + [.012, .013, .02])[m]
glow = np.zeros((H, W, 3)); gd = []
def light(x, y, s, c, k): gd.append((x, y, s, c, k))
t = int((.30) * W); tip = int(.40 * H) - 74                                 # a tower on the hill, lit
for y in range(tip, int(.41 * H)): w_ = 2 + (4 if y > tip + 30 else 0) + (8 if tip + 34 < y < tip + 46 else 0); C[y, t - w_:t + w_] = [.10, .16, .22] if not (tip + 34 < y < tip + 46) else [.34, .50, .62]
light(t, tip + 40, 26, (.25, .5, .75), .6); light(t, tip, 7, (1, .1, .05), 1.2)
def block(x0, x1, top, wall, lit, cw, ch, on, warm, seed, balcony=False):
    q = np.random.default_rng(seed); x0, x1, top = int(x0), int(x1), int(top); C[top:, max(x0, 0):x1] = wall * (1 + .1 * q.random()); C[top:, max(x0, 0):max(x0, 0) + 2] *= 1.5; C[top:top + 2, max(x0, 0):x1] = wall * 2.0
    for y in range(top + ch, H - ch, ch):
        for x in range(x0 + cw // 2, x1 - cw, cw):
            if q.random() < on and x > 0 and x + cw < W:
                c = np.array([1.0, .74, .42]) if q.random() < warm else np.array([.72, .86, 1.0]) if q.random() < .7 else np.array([.55, 1.0, .75]); k = lit * q.uniform(.25, 1.0); a, b = int(cw * .22), int(ch * .30); h_ = int(ch * .72); C[y + b:y + h_, x + a:x + cw - a] = c * k * q.uniform(.8, 1, (h_ - b, 1, 1)); 
                if cw > 12: C[y + b:y + h_, x + cw // 2:x + cw // 2 + 1] *= .3
                if q.random() < .3: C[y + b:y + b + max(1, int((h_ - b) * q.uniform(.3, .7))), x + a:x + cw - a] *= .45
for lay, (n, w0, w1, t0, t1, wall, lit, cw, ch, on) in enumerate(((26, 26, 60, .47, .60, .020, .50, 5, 6, .30), (15, 50, 110, .50, .70, .018, .75, 9, 11, .24), (8, 110, 210, .62, .84, .014, .95, 19, 23, .20))):
    x = -20
    while x < W: w_ = r.uniform(w0, w1); block(x, x + w_, r.uniform(t0, t1) * H, np.array([1.0, 1.04, 1.25]) * wall, lit, cw, ch, on, .62, int(r.integers(1 << 30))); x += w_ + r.uniform(-4, 14) * (lay + 1)
    C += (np.array([.030, .026, .040]) * [1.0, .7, .3][lay]) * np.clip((yy - .40) * 2.4, 0, 1)[..., None]            # wet air between one row and the next
img = Image.fromarray((np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
for x, y, h_ in ((.12, .640, 30), (.66, .575, 20), (.905, .69, 40)): X, Y_ = x * W, y * H; w_ = max(2, h_ // 9); d.line((X, Y_ - h_, X, Y_), fill=(255, 70, 60), width=w_); d.line((X - h_ * .32, Y_ - h_ * .66, X + h_ * .32, Y_ - h_ * .66), fill=(255, 70, 60), width=w_); light(X, Y_ - h_ * .5, h_ * 1.5, (1, .10, .08), .75)
for x, y, s, tx, c, up in ((.335, .735, 30, "노래방", (255, 80, 170), True), (.53, .800, 36, "치킨", (255, 170, 60), True), (.80, .765, 30, "PC방", (90, 210, 255), True), (.215, .855, 38, "약국", (80, 255, 130), False), (.705, .885, 34, "24시 편의점", (150, 200, 255), False)):
    X, Y_ = int(x * W), int(y * H); f = K(s)
    if up:
        d.rectangle((X - 6, Y_ - 6, X + s + 8, Y_ + len(tx) * (s + 2) + 6), fill=(18, 16, 24), outline=tuple(int(q * .8) for q in c), width=2); [d.text((X + 1, Y_ + i * (s + 2)), ch, font=f, fill=c) for i, ch in enumerate(tx)]; light(X + s / 2, Y_ + len(tx) * s / 2, s * 2.0, tuple(q / 255 for q in c), .75)
    else: w_ = d.textlength(tx, font=f); d.rectangle((X - 8, Y_ - 5, X + w_ + 8, Y_ + s + 9), fill=(20, 22, 26), outline=tuple(int(q * .7) for q in c), width=2); d.text((X, Y_), tx, font=f, fill=c); light(X + w_ / 2, Y_ + s / 2, s * 2.2, tuple(q / 255 for q in c), .75)
for i in range(26): light(r.uniform(0, W), r.uniform(.80, 1.0) * H, r.uniform(10, 26), (1, .62, .28), r.uniform(.25, .8))
C = (np.asarray(img) / 255.) ** 2.2; Y, X = np.mgrid[0:H, 0:W]
for x, y, s, c, k in gd: D = ((X - x) ** 2 + (Y - y) ** 2) / s ** 2; C += (np.exp(-D) * .35 + .12 / (1 + D * 1.2) ** 1.6)[..., None] * np.array(c) * k
small = Image.fromarray((np.clip(C, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); soft = small.filter(ImageFilter.GaussianBlur(9)); C = np.asarray(small) / 255. * .92 + np.asarray(soft) / 255. * .30
Image.fromarray((np.clip(C, 0, 1) ** 1.35 * 255).astype(np.uint8)).resize((1024, 808), Image.LANCZOS).save(os.path.join(OUT, "city.png")); print("ok")
