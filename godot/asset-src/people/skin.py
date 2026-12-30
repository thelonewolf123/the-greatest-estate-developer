"""Skin textures: the CC0 MakeHuman skins laid out again so the face gets most
of the pixels, sharpened and given pores, plus a matching normal/roughness map.

Atlas 2048x1024. The head island sits on the left 1408 px, warped so the face
front is about twice its old density; hands and body share the right strip."""
import functools, os, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from mh import MHDATA, base

AW, AH, HW = 2048, 1024, 1408
FA = PchipInterpolator([0, .16, .33, .5, .67, .84, 1], [0, .085, .24, .5, .76, .915, 1])   # across the face
FB = PchipInterpolator([0, .25, .48, .68, .88, 1], [0, .10, .30, .64, .93, 1])              # crown to chin
gA = np.linspace(0, 1, 4001); IA = lambda y: np.interp(y, FA(gA), gA); IB = lambda y: np.interp(y, FB(gA), gA)
HEAD = (1300, 360, 744, 1400)
#        source rect (px of 2048: x, y, w, h)   -> atlas rect
RECTS = {"body": ((0, 30, 1562, 1760), (1412, 4, 540, 696)),
         "hand": ((735, 1635, 850, 411), (1412, 706, 632, 312)),
         "foot": ((30, 1690, 715, 356), (1956, 4, 90, 60)),
         "mouth": ((1535, 1755, 375, 265), (1956, 70, 90, 64))}


@functools.lru_cache(None)
def layout():
    """New UVs per body-face corner: (F,4,2) in 0..1 (v down), and each face's region name."""
    _, uv, q, qt, g = base()
    px = uv[qt] * 2048; px[..., 1] = 2048 - px[..., 1]
    c = px.mean(1); out = np.zeros_like(px); reg = np.array(["none"] * len(q), dtype=object)
    x, y = c[:, 0], c[:, 1]
    body = g == "body"
    head = body & (x > 1295) & (y > 340) & (y < 1765) & (px[..., 0].min(1) > 1290)
    hand = body & (y > 1625) & (x > 725) & (x < 1590) & ~head
    foot = body & (y > 1690) & (x < 745)
    mouth = body & (x > 1530) & (y > 1755)
    reg[body] = "body"; reg[foot] = "foot"; reg[hand] = "hand"; reg[mouth] = "mouth"; reg[head] = "head"
    a = np.clip((px[..., 1] - HEAD[1]) / HEAD[3], 0, 1); b = np.clip((px[..., 0] - HEAD[0]) / HEAD[2], 0, 1)
    out[..., 0], out[..., 1] = FA(a) * HW, FB(b) * AH
    for n, (s, d) in RECTS.items():
        m = reg == n
        out[m, :, 0] = d[0] + (px[m][..., 0] - s[0]) / s[2] * d[2]; out[m, :, 1] = d[1] + (px[m][..., 1] - s[1]) / s[3] * d[3]
    return out / [AW, AH], reg


@functools.lru_cache(None)
def scalp():
    """Where the photos show a shaved scalp, 0..1 over the atlas."""
    from PIL import ImageDraw
    from mh import morph
    from hair import scalp_mask
    class P: pass
    p = P(); p.v = morph(dict(gender=1., age=.5)); p.male = True
    try: m = scalp_mask(p)
    except Exception:
        from person import Person
        m = scalp_mask(Person(dict(gender=1., age=.5)))
    uv, reg = layout(); q = base()[2]; im = Image.new("L", (AW, AH)); d = ImageDraw.Draw(im)
    for f in np.where(reg == "head")[0]: d.polygon([(float(a) * AW, float(b) * AH) for a, b in uv[f]], fill=int(255 * m[q[f]].mean()))
    return np.asarray(im, np.float32) / 255


def _pores(shape, seed, scale):
    """Little pits: thresholded band noise, 0..1."""
    r = np.random.default_rng(seed); n = r.standard_normal(shape)
    d = gaussian_filter(n, scale, mode="wrap") - gaussian_filter(n, scale * 2.2, mode="wrap"); d /= d.std()
    return np.clip(d - .55, 0, 3) / 3


def _above():
    """The crown island above the brow line, so receding and bald heads are clean too."""
    y, x = np.mgrid[0:AH, 0:AW]; u = np.abs(x / HW - .5)
    line = 235 + 420 * np.clip((u - .26) / .24, 0, 1) ** 1.2                 # behind the ears the hair runs lower
    return ((x < HW) & (y < line)).astype(np.float32)


def atlas(name, tone=None, sat=1., seed=1):
    src = np.asarray(Image.open(f"{MHDATA}/skins/textures/{name}.png").convert("RGB"), np.float32) / 255
    src = src.copy(); flat = src[60:90, 60:90].mean((0, 1)); src[1530:, 1990:] = flat     # the CC0 mark, outside the skin
    for x, y, w, h in ((595, 1300, 300, 420), (640, 600, 60, 60), (870, 600, 60, 60)): src[y:y + h, x:x + w] = src[y - 30:y - 10, x + w // 2 - 10:x + w // 2 + 10].mean((0, 1))
    out = np.zeros((AH, AW, 3), np.float32); out[:] = src[60:90, 60:90].mean((0, 1))
    yy, xx = np.mgrid[0:AH, 0:HW] + .5
    sx, sy = HEAD[0] + IB(yy / AH) * HEAD[2], HEAD[1] + IA(xx / HW) * HEAD[3]
    for k in range(3): out[:, :HW, k] = map_coordinates(src[..., k], [sy - .5, sx - .5], order=3, mode="nearest")
    for s, d in RECTS.values():
        im = Image.fromarray((src[s[1]:s[1] + s[3], s[0]:s[0] + s[2]] * 255).astype(np.uint8)).resize((d[2], d[3]), Image.LANCZOS)
        out[d[1]:d[1] + d[3], d[0]:d[0] + d[2]] = np.asarray(im, np.float32) / 255
    # the photos show a shaved head: grow it over with skin from the brow, hair is laid on by the shader
    m = np.clip(gaussian_filter(np.maximum(scalp(), _above()), 9) * 1.25, 0, 1)[..., None]
    lump = out.mean(-1); lump = gaussian_filter(lump, 2) - gaussian_filter(lump, 16); ok = (1 - m) * (np.mgrid[0:AH, 0:AW][0] < 420)[..., None] * (np.mgrid[0:AH, 0:AW][1] < HW)[..., None]
    g = lambda a: gaussian_filter(a, (70, 70, 0)); soft = g(out * ok) / np.maximum(g(ok), 1e-3); far = out[330:380, 560:850].mean((0, 1)); t = np.clip(g(ok) * 12, 0, 1); soft = (soft * t + far * (1 - t)) * (1 + np.clip(lump, -.02, .02)[..., None])
    out = out * (1 - m) + soft * m
    fine = out - gaussian_filter(out, (1.6, 1.6, 0)); out += fine * .9            # bring back what the enlargement softened
    lum = out.mean(-1); p = _pores(lum.shape, seed, 1.15)
    blot = gaussian_filter(np.random.default_rng(seed + 5).standard_normal(lum.shape), 9); blot /= blot.std()
    fade = np.ones_like(lum); fade[:, HW:] = .15; fade[70:134, 1950:] = 0; p = p * fade
    out *= (1 - .10 * p)[..., None]; out *= 1 + blot[..., None] * fade[..., None] * np.array([.004, .011, .013])
    if tone is not None:
        m = out[200:900, 300:1100].mean((0, 1)); out = out * (np.array(tone) / m)
    g = out.mean(-1, keepdims=True); out = g + (out - g) * sat
    out = out * np.array([.86, .845, .84])                  # photo skin is brighter than skin
    return np.clip(out, 0, 1), p


def relief(rgb, pores, wrinkle=1.):
    """Tangent-space normal (RG) and roughness (B) from the photo's fine shading."""
    lum = np.log(np.maximum(rgb.mean(-1), .02))
    h = (lum - gaussian_filter(lum, 7)) * .9 * wrinkle + (gaussian_filter(lum, 2) - gaussian_filter(lum, 14)) * .9 * wrinkle
    h = np.clip(h, -.35, .35) - pores * .16
    h[70:134, 1950:] = 0
    h = gaussian_filter(h, .6)
    gx, gy = np.gradient(h, axis=1) * 2.6, np.gradient(h, axis=0) * 2.6
    n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    rough = np.clip(.52 + pores * .25 - (gaussian_filter(lum, 1) - gaussian_filter(lum, 9)) * .4, .3, .85)
    return np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, rough], -1)


SKINS = {"man_young": ("young_lightskinned_male_diffuse", .7), "man_mid": ("middleage_lightskinned_male_diffuse", 1.), "man_old": ("old_lightskinned_male_diffuse", 1.35),
         "man_dark": ("young_darkskinned_male_diffuse", .9), "woman_young": ("young_lightskinned_female_diffuse", .55), "woman_mid": ("middleage_lightskinned_female_diffuse", .8),
         "woman_old": ("old_lightskinned_female_diffuse", 1.2), "woman_dark": ("young_darkskinned_female_diffuse", .8)}


def save(a, path, q):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, quality=q, method=6)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for i, (k, (src, wr)) in enumerate(SKINS.items()):
        if len(sys.argv) > 2 and k not in sys.argv[2:]: continue
        a, p = atlas(src, seed=i + 1); save(a, f"{out}/skin_{k}.webp", 88); save(relief(a, p, wr), f"{out}/skin_{k}_n.webp", 88)
        print(k, os.path.getsize(f"{out}/skin_{k}.webp") // 1024, os.path.getsize(f"{out}/skin_{k}_n.webp") // 1024, "KB")
