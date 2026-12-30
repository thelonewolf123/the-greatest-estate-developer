"""Hewn oak, worn boards, bark, flaking paint."""
from skins_base import *


def grain(knots, metres, seed, wander=.02, rings=150, long=3, fine=1.0):
    """The run of the fibres along x. knots: rows of x, y (0..1), radius m. Returns the bent
    coordinate, the ring value, knot mask, distance in knot radii, streaks."""
    X, Y = coords(); psi = Y + noise(2, 3, octaves=3, seed=seed) * wander + noise(5, 9, octaves=2, seed=seed + 1) * wander * .22
    near = np.zeros_like(X); core = np.full_like(X, 9.)
    for (kx, ky, kr) in knots:
        a = X - kx; a -= np.round(a); b = Y - ky; b -= np.round(b); a = a * metres; b = b * metres
        d2 = (a / 2.6) ** 2 + b * b; f = kr * kr * 1.15 / np.maximum(d2, kr * kr * .30); psi = psi - (b / metres) * f * np.exp(-d2 / (kr * 7) ** 2)
        w = np.sqrt((a / 1.35) ** 2 + b * b) / kr; core = np.minimum(core, w); near = np.maximum(near, np.exp(-d2 / (kr * 3.2) ** 2))
    k = 1 - ss(.75, 1.15, core + .16 * noise(40, octaves=2, seed=seed + 2))
    ring = noise(1, rings, octaves=2, seed=seed + 3, y=psi, gain=.5)
    streak = noise(long, 260, octaves=3, seed=seed + 4, y=psi, gain=.62); hair = noise(long * 5, 700, octaves=1, seed=seed + 5, y=psi)
    band = noise(2, 26, octaves=3, seed=seed + 6, y=psi, gain=.6)
    return psi, ring, k, core, near, streak, hair, band


def checks(psi, seed, count=46, length=(.10, .42), width=(.0012, .0045), metres=1.5):
    """Long drying cracks that follow the fibres."""
    X, Y = coords(); r = np.random.default_rng(seed); out = np.zeros_like(X); w1 = noise(26, 60, octaves=3, seed=seed + 1) * .0016
    for _ in range(count):
        x, y = r.random(2); L = r.uniform(*length); W = r.uniform(*width) * (.5 + .5 * L / length[1])
        a = X - x; a -= np.round(a); m = np.abs(a) < L / 2
        j, i = int(x * N) % N, int(y * N) % N; ref = psi[i, j] - Y[i, j]
        b = psi + w1 - (y + ref); b -= np.round(b); t = np.clip(1 - np.abs(a) / (L / 2), 0, 1)
        g = W * np.sqrt(t) * (.7 + .5 * noise_line(X, r)); q = 1 - np.abs(b) * metres / np.maximum(g, 1e-5); out = np.maximum(out, np.where(m, np.clip(q * 1.8, 0, 1), 0))
    return out

def noise_line(X, r):
    p = r.random(3) * 6.28; return .5 + .5 * np.sin(X * 6.2832 * 9 + p[0]) * np.sin(X * 6.2832 * 23 + p[1])


def oak():
    metres = 1.5; r = np.random.default_rng(41)
    knots = [(.13, .21, .026), (.62, .37, .017), (.83, .74, .031), (.34, .62, .012), (.47, .88, .020), (.93, .09, .011), (.71, .56, .009), (.22, .43, .008)]
    psi, ring, k, core, near, streak, hair, band = grain(knots, metres, 400, .016, 120, 3)
    X, Y = coords()
    # the adze: shallow dished cuts across the face, meeting in low ridges
    P, R = scatter(170, metres, 420, (1, 1.8), 60, (.62, 1.0)); bend = (noise(8, octaves=2, seed=421) * .012, noise(8, octaves=2, seed=422) * .012)
    ids, d = cells(P, R ** 2 * .4, metres, .012, bend, (.62, 1.0)); u, v = offsets(ids, P, metres); rr = np.random.default_rng(423)
    dish = np.minimum(d, .035) / .035; face = blur(-dish * .0011 + u * per(ids, rr.normal(0, .020, len(P))) + v * per(ids, rr.normal(0, .045, len(P))), 7) * ss(-.5, .4, noise(3, 5, octaves=2, seed=424))
    ck = checks(psi, 430, 24, (.08, .55), (.0008, .0034)); ck2 = checks(psi, 431, 150, (.03, .20), (.0004, .0011)); big = noise(3, 5, octaves=3, seed=432)
    ck *= ss(1.25, 1.9, core); ck2 *= ss(1.1, 1.6, core)
    kr = .5 + .5 * np.sin(core * 17 + noise(30, seed=433) * 1.4); weather = ss(-.45, .55, noise(4, 7, octaves=4, seed=434))
    h = face + big * .0022 + ring * .00062 + streak * .00075 * (.5 + weather * .8) + hair * .00016 + near * .0032 * (1 - k * .5) + k * (kr * .0005 - .0008) - ck * .0095 - ck2 * .0026
    kc = checks(psi, 435, 14, (.02, .05), (.001, .003)); h -= k * kc * .004
    # colour: tan heart under a silver-grey skin, dark in every groove
    heart = ramp(.5 + .30 * ring + .30 * streak + .22 * band, [(0, "#453627"), (.35, "#625039"), (.65, "#7d6950"), (1, "#958266")])
    silver = ramp(.5 + .26 * ring + .42 * streak + .18 * band, [(0, "#50493f"), (.4, "#756d60"), (.7, "#91897a"), (1, "#aaa292")])
    c = mix(heart, silver, .34 + .52 * weather); c *= (1 + .10 * hair + .07 * white(436, .6) * .6 + .10 * big)[..., None]
    kn = ramp(.55 * kr + .25 + .2 * noise(50, seed=437), [(0, "#2a1d13"), (.6, "#4e3823"), (1, "#6a4d31")]); c = mix(c, kn, k * .86); c = mix(c, hexc("#4a3521"), np.clip(near - k, 0, 1) * .32)
    c *= (1 + 14 * np.clip(face, -.004, .004) * 2)[..., None]; c = mix(c, hexc("#1b140e"), np.clip(ck * 1.1, 0, 1) * .93); c = mix(c, hexc("#2c2118"), ck2 * .72)
    worm = ss(3.0, 3.5, white(438, 1.6)) * ss(.0, .4, noise(5, seed=439)); c = mix(c, hexc("#1f160f"), worm * .8); h -= worm * .002
    c = mix(c, hexc("#5d6048"), ss(.35, .8, noise(7, octaves=5, seed=440, gain=.6)) * .20)
    save(4, "oak", c, h, np.clip(.80 + .10 * weather - .05 * ring - .12 * (1 - weather) * ss(0, 1, dish), 0, 1), metres, bump=1.25, reach=.022, shade=.45)
