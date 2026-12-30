"""The eye and mouth textures: a CC0 MakeHuman eyeball photo with its iris
turned neutral so a colour can be laid over it, and a painted tooth strip."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from mh import MHDATA

def eye():
    im = np.asarray(Image.open(f"{MHDATA}/eyes/materials/grey_eye.png").convert("RGB"), np.float32) / 255
    cx, cy, R, ri = 722., 304., 292., .400          # eyeball centre and radius, iris share of it
    n = 512; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; r = np.hypot(x, y); a = np.arctan2(y, x)
    I = .50                                          # iris edge in the new texture (share of the eye's radius)
    s = np.where(r < I, r / I * ri, ri + (np.clip(r, I, 1) - I) / (1 - I) * (.93 - ri))
    out = np.stack([map_coordinates(im[..., k], [cy + np.sin(a) * s * R, cx + np.cos(a) * s * R], order=3, mode="nearest") for k in range(3)], -1)
    iris = np.clip((I * 1.02 - r) / .03, 0, 1)
    g = out.mean(-1); g = g / np.percentile(g[(r < .45) & (r > .2)], 80)
    sc = out / out[(r > .6) & (r < .8)].mean((0, 1)) * np.array([.80, .765, .735])
    out = sc * (1 - iris[..., None]) + np.clip(g, 0, 1.2)[..., None] * .8 * iris[..., None]
    return np.clip(out, 0, 1), iris

def strip():
    """Upper teeth on the top half, lower on the bottom; v runs gum to edge to gum."""
    w, h = 512, 128; out = np.zeros((h * 2, w, 3), np.float32); rng = np.random.default_rng(3)
    wd = np.array([.7, .75, .72, .8, .82, .95, 1.15, 1.15, .95, .82, .8, .72, .75, .7]); e = np.concatenate([[0], np.cumsum(wd)]) / wd.sum()
    for j in range(2):
        v = (np.arange(h) + .5) / h; v = v if j == 0 else 1 - v           # 0 at the gum
        ed = e if j == 0 else (np.arange(17) / 16)
        gum = np.array([.62, .27, .26]); img = np.zeros((h, w, 3)); img[:] = gum * (.75 + .25 * v[:, None, None])
        for i in range(len(ed) - 1):
            a, b = ed[i] * w, ed[i + 1] * w; x = np.arange(w) + .5; u = (x - (a + b) / 2) / ((b - a) / 2)
            root = .34 + .10 * u ** 2; tip = .97 - .07 * np.abs(u) ** 3
            m = np.clip((1 - np.abs(u)) * 14, 0, 1)[None] * np.clip((v[:, None] - root[None]) * 22, 0, 1) * np.clip((tip[None] - v[:, None]) * 22, 0, 1)
            c = np.array([.86, .80, .70]) * (1 - .05 * rng.random()) * (1 - .16 * np.abs(u)[None, :, None] ** 3) * (.90 + .10 * v[:, None, None])
            img = img * (1 - m[..., None]) + c * m[..., None]
        out[j * h:(j + 1) * h] = gaussian_filter(img, (.8, .8, 0))
    return out

if __name__ == "__main__":
    a, i = eye(); Image.fromarray((np.dstack([a, i]) * 255).astype(np.uint8), "RGBA").save(sys.argv[1] + "/eye.webp", quality=90, exact=True)
    Image.fromarray((strip() * 255).astype(np.uint8)).save(sys.argv[1] + "/teeth.webp", quality=88)
