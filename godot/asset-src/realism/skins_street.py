"""What people walk on: cobbles, mud, gravel, flagstones, floor boards."""
from skins_base import *
from skins_wall import _field
from skins_wood import grain, checks


def _tufts(where, metres, seed, count, size=(.012, .032), blades=(5, 11)):
    """Blades of grass that grow where `where` is high: strokes for straws()."""
    r = np.random.default_rng(seed); p = np.clip(where, 0, None).ravel(); p = p / p.sum(); k = r.choice(len(p), count, p=p); y, x = np.divmod(k, N); S = []
    px = N / metres
    for a, b in zip(x, y):
        for _ in range(r.integers(*blades)):
            t = r.uniform(0, 6.28); L = r.uniform(*size) * px; S.append((a + r.normal(0, 3), b + r.normal(0, 3), math.cos(t) * L, math.sin(t) * L, r.uniform(.9, 1.7), .004, r.uniform(.006, .016), r.uniform(-4, 4), .0008))
    return np.array(S)


def cobble():
    metres, n = 3.0, 360
    h, q, t, ids, P, R, u, v, r = _field(n, metres, 511, .0026, .026, (1, 1.75), .009, (.84, 1.0), .007, .036)
    X, Y = coords(); ox, oy = per(ids, r.random(n)), per(ids, r.random(n))
    rock = noise(34, octaves=5, seed=520, gain=.55, x=X + ox, y=Y + oy); pit = ss(1.8, 3.2, white(521, 1.5)); m = ss(-.001, .004, q)
    H = h + m * (rock * .0022 + white(522, .8) * .00012 - pit * .0010) + per(ids, r.normal(0, .0035, n)) * m
    fill = .55 + .45 * ss(-.3, .5, noise(4, octaves=3, seed=523)); dirt = .0015 + .0085 * fill + .0030 * noise(20, octaves=4, seed=524) + .0007 * white(525, 1.2)
    hard = ss(-.0008, .0022, H - dirt); H = np.maximum(H, dirt)
    pal = np.array([hexc(x) for x in ["#7d7870", "#6c6862", "#8a8275", "#756e65", "#928675", "#605e5b", "#807668", "#88847c", "#796c5e", "#6d6b66"]])
    c = (pal[r.integers(0, len(pal), n)] * r.uniform(.80, 1.10, (n, 1)))[ids].astype(np.float32); c = c * (1 + .16 * rock + .05 * white(526, .7))[..., None]
    c = mix(c, hexc("#a29b8f"), ss(.62, 1.0, t) * .22); c = mix(c, hexc("#8a7258"), ss(.2, .7, noise(18, octaves=4, seed=527)) * .20)
    c = mix(c, hexc("#5a4c3b"), (1 - ss(.15, .85, t)) * .55); c = mix(c, hexc("#6a5a45"), ss(.0, .6, noise(5, octaves=5, seed=528, gain=.6)) * .32)       # trodden dirt over the tops
    e = ramp(.5 + .5 * noise(26, octaves=5, seed=529, gain=.65), [(0, "#362c23"), (.5, "#52453a"), (1, "#766855")]) * (1 + .10 * white(530, .8))[..., None]
    grit = ss(1.9, 2.6, white(531, 1.9)); e = mix(e, hexc("#8d8373"), grit * .7); H += (1 - hard) * grit * .0012; c = mix(e, c, hard)
    green = ss(.05, .42, noise(5, octaves=4, seed=532, gain=.6)) * (1 - hard); mossy = green * (.6 + .4 * noise(40, seed=533)); c = mix(c, hexc("#4a5328"), np.clip(mossy, 0, 1) * .62); H += np.clip(mossy, 0, 1) * .0022 * (1 + .6 * white(534, 1.6))
    S = _tufts(green ** 2, metres, 535, 620); z, i, k, a = straws(S, H); g = i >= 0; tone = np.random.default_rng(536).uniform(.6, 1.1, len(S))
    gc = mix(hexc("#3f4a1e"), hexc("#8a9148"), k) * per(np.maximum(i, 0), tone)[..., None]; c = np.where(g[..., None], gc, c); H = z
    rough = np.where(g, .85, .93 * (1 - hard) + hard * (.80 - .22 * ss(.6, 1.0, t) + .10 * rock)); save(8, "cobble", c, H, rough, metres, bump=.95, reach=.04, shade=.5)


def _press(H, x, y, a, parts, deep, metres):
    """Press a foot into the ground: parts are ellipses (along, across, length, width) in metres."""
    px = N / metres; R = int(.24 * px); yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32); u = (xx * math.cos(a) + yy * math.sin(a)) / px; v = (-xx * math.sin(a) + yy * math.cos(a)) / px
    d = np.full_like(u, 9.)
    for (p, q, l, w) in parts: d = np.minimum(d, (np.sqrt(((u - p) / l) ** 2 + ((v - q) / w) ** 2) - 1) * min(l, w))
    i = (np.arange(-R, R) + int(y * N)) % N; j = (np.arange(-R, R) + int(x * N)) % N; g = np.ix_(i, j); old = H[g]
    base = np.sort(old[np.abs(d) < .02])[len(old[np.abs(d) < .02]) // 2] if (np.abs(d) < .02).any() else 0; inn = 1 - ss(-.008, .001, d)
    H[g] = old * (1 - inn) + (base - deep + old * .25) * inn + deep * .42 * np.exp(-((d - .010) / .012) ** 2) * (1 - inn)


def mud():
    metres = 4.0; r = np.random.default_rng(61); X, Y = coords()
    sag = noise(4, octaves=3, seed=600) * .020; H = sag + noise(18, octaves=4, seed=601, gain=.55) * .011 + noise(9, octaves=3, seed=602, ridged=True) * .007
    P, R = scatter(520, metres, 616, (1, 3)); ids, d = cells(P, R ** 2 * .5, metres, .010, (noise(24, octaves=3, seed=617) * .05, noise(24, octaves=3, seed=618) * .05)); H += ss(0, .035, d) * .008 * per(ids, r.random(520) ** 2) * ss(-.3, .4, noise(5, octaves=2, seed=619))      # clods
    BOOT = [(.045, 0, .075, .046), (-.085, .004, .042, .034)]; HOOF = [(0, .030, .055, .017), (0, -.030, .055, .017), (.048, 0, .020, .040)]; SPLIT = [(0, .019, .045, .014), (0, -.019, .045, .014)]
    for _ in range(5):                                 # people and beasts crossing
        x, y = r.random(2); a = r.uniform(0, 6.28); kind = r.integers(0, 3); step = [.62, .85, .5][kind]
        for k in range(r.integers(4, 8)):
            s = 1 if k % 2 else -1; _press(H, x - math.sin(a) * s * .10 / metres, y + math.cos(a) * s * .10 / metres, a + r.normal(0, .15), [BOOT, HOOF, SPLIT][kind], r.uniform(.006, .017), metres)
            x += math.cos(a) * step / metres; y += math.sin(a) * step / metres; a += r.normal(0, .12)
    for _ in range(26): _press(H, *r.random(2), r.uniform(0, 6.28), [BOOT, HOOF, SPLIT][r.integers(0, 3)], r.uniform(.003, .009), metres)
    H = blur(H, 2.2) + noise(34, octaves=5, seed=603, gain=.66) * .0085 + noise(22, octaves=4, seed=620, ridged=True, gain=.55) * .0045 + white(604, 1.4) * .0005 + white(605, .8) * .0002
    P, R = scatter(110, metres, 606, (1, 2.2)); ids, d = cells(P, R ** 2 * .3, metres, .004, (noise(20, octaves=3, seed=607) * .06, noise(20, octaves=3, seed=608) * .06)); dry = ss(.012, .035, H) * ss(-.1, .3, noise(3, octaves=2, seed=609))
    ck = (1 - ss(.0008, .0035, d)) * dry; H -= ck * .006
    level = np.quantile(H, .11) + noise(3, octaves=2, seed=610) * .003 - .03 * ss(-.004, .004, sag); pool = ss(.0, .0022, level - H); damp = 1 - ss(.0, .020, H - level)
    c = ramp(.5 + .5 * noise(9, octaves=6, seed=611, gain=.62), [(0, "#42372d"), (.4, "#584a3b"), (.7, "#6b5c4a"), (1, "#83735f")]); c *= (1 + 14 * np.clip(blur(H, 2) - blur(H, 40), -.02, .02) + .07 * white(612, .9))[..., None]
    c = mix(c, hexc("#33271c"), damp * .70); c = mix(c, hexc("#2a1f16"), ck * .8); stone = ss(2.7, 3.1, white(613, 4.2)); c = mix(c, mix(hexc("#8b8272"), hexc("#5f5a52"), ss(-.5, .5, noise(60, seed=614))), stone * .85); H += stone * .004
    S = np.column_stack([r.uniform(0, N, 700), r.uniform(0, N, 700), *(lambda a, L: (np.cos(a) * L, np.sin(a) * L))(r.uniform(0, 6.28, 700), r.uniform(10, 46, 700)), r.uniform(.8, 1.5, 700), np.zeros(700), np.zeros(700), r.uniform(-5, 5, 700), np.full(700, .0011)])
    zz, i, _, _ = straws(S, np.zeros((N, N))); st = (i >= 0) & (noise(5, octaves=2, seed=615) > -.05); H += np.where(st, zz, 0); c = np.where(st[..., None], mix(c, hexc("#a18a5c"), .30 + .55 * per(np.maximum(i, 0), r.random(700))), c)
    c = mix(c, hexc("#2b221a"), pool * .82); film = np.maximum(H, level) * pool + H * (1 - pool); H = np.where(pool > .5, level + (H - level) * .06, film)
    rough = np.clip(.95 - .42 * damp * (1 - pool) - .87 * pool, .07, 1); save(9, "mud", c, H, rough, metres, bump=1.0, reach=.06, shade=.45)


def gravel():
    metres = 3.0; r = np.random.default_rng(71); H = noise(3, octaves=3, seed=700) * .010 + noise(14, octaves=5, seed=701, gain=.6) * .0060 + noise(60, octaves=3, seed=736) * .0012; X, Y = coords()
    c = ramp(.5 + .5 * noise(6, octaves=6, seed=702, gain=.62), [(0, "#54483a"), (.45, "#6e6050"), (.75, "#83745f"), (1, "#988974")]); full = ss(-.25, .45, noise(4, octaves=3, seed=703))
    c = mix(c, hexc("#4a3e31"), ss(-.1, .7, noise(9, octaves=5, seed=704, gain=.6)) * .5); rough = np.full((N, N), .95, np.float32)
    pal = np.array([hexc(x) for x in ["#8f877a", "#756f66", "#a3998a", "#655f58", "#94836c", "#b2a998", "#7f6f5e", "#6d6b69"]])
    for n, sz, up, seed, need in ((900, (1, 2.6), .0075, 710, .62), (3000, (1, 2.2), .0040, 720, .85)):
        P = r.random((n, 2)); s = np.exp(r.uniform(np.log(sz[0]), np.log(sz[1]), n)) * (.0085 if n < 1000 else .0042); ids, dist = _pebbles(P, s, metres, r.uniform(0, 3.14, n), r.uniform(.62, .95, n), seed)
        keep = r.random(n) < need; show = (per(ids, keep) > .5) & (full + per(ids, r.uniform(-.4, .4, n)) > .15); t = np.clip(1 - dist, 0, 1) * show; dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); m = ss(.0, .16, t)
        H = H + dome * per(ids, s) * .52 * m + m * .0006 * noise(90, octaves=2, seed=seed + 1); sc = (pal[r.integers(0, len(pal), n)] * r.uniform(.8, 1.12, (n, 1)))[ids].astype(np.float32) * (1 + .14 * noise(80, octaves=3, seed=seed + 2))[..., None]
        ring = ss(.0, .05, 1.25 - dist) * (1 - m) * show; c = mix(c, hexc("#4b3d2e"), ring * .5); c = mix(c, mix(sc, hexc("#6e6050"), .22), m); rough = rough - .12 * m
    H += white(730, 1.1) * .0005 + white(731, .7) * .0002; c *= (1 + .09 * white(732, .8) + .05 * noise(50, octaves=3, seed=733))[..., None]
    S = _tufts(ss(-.1, .7, noise(7, octaves=5, seed=734, gain=.65)) ** 2, metres, 735, 110, (.008, .022)); z, i, k, _ = straws(S, H); g = i >= 0; c = np.where(g[..., None], mix(hexc("#4d5528"), hexc("#97965a"), k), c)
    save(10, "gravel", c, z, rough, metres, bump=1.1, reach=.03, shade=.5)

@njit(parallel=True, cache=True)
def _peb(P, s, metres, ang, sq, bx, by, n):
    ids = np.zeros((n, n), np.int32); D = np.full((n, n), 9.0, np.float32); B = 32; count = np.zeros((B, B), np.int32); cell = np.zeros((B, B, 64), np.int32)
    for m in range(len(P)):
        i = int(P[m, 1] * B) % B; j = int(P[m, 0] * B) % B
        if count[i, j] < 64: cell[i, j, count[i, j]] = m; count[i, j] += 1
    for i in prange(n):
        for j in range(n):
            x = (j + .5) / n; y = (i + .5) / n; ci = int(y * B); cj = int(x * B)
            for a in range(-1, 2):
                for b in range(-1, 2):
                    p = (ci + a) % B; q = (cj + b) % B
                    for k in range(count[p, q]):
                        m = cell[p, q, k]; u = x - P[m, 0]; u -= round(u); v = y - P[m, 1]; v -= round(v); u = u * metres + bx[i, j] * s[m]; v = v * metres + by[i, j] * s[m]
                        c = math.cos(ang[m]); e = math.sin(ang[m]); g = math.sqrt((u * c + v * e) ** 2 + ((-u * e + v * c) / sq[m]) ** 2) / s[m]
                        if g < D[i, j]: D[i, j] = g; ids[i, j] = m
    return ids, D

def _pebbles(P, s, metres, ang, sq, seed):
    return _peb(P, s.astype(float), metres, ang, sq, noise(110, octaves=2, seed=seed + 7) * .5, noise(110, octaves=2, seed=seed + 8) * .5, N)


def flags():
    metres = 3.0; bend = (noise(8, octaves=3, seed=800) * .016, noise(8, octaves=3, seed=801) * .016)
    ids, L, R, T, B, row, blocks = courses([.62, .48, .70, .55, .65], (.42, .95), metres, 802, .10, bend); n = len(blocks); r = np.random.default_rng(803); X, Y = coords(); ox, oy = per(ids, r.random(n)), per(ids, r.random(n))
    q = inset(L, R, T, B, .035) - .006 - .003 * noise(30, octaves=3, seed=804); m = ss(-.001, .004, q); t = np.clip(q / .022, 0, 1); dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    slab = noise(7, octaves=5, seed=805, gain=.5, x=X + ox, y=Y + oy); fine = noise(48, octaves=4, seed=806, gain=.6, x=X + ox, y=Y + oy); flake = ss(.0, .06, noise(6, octaves=4, seed=807, x=X + ox, y=Y + oy))
    wear = np.minimum(np.minimum(L, R), np.minimum(T, B)); H = m * (dome * .010 + slab * .0040 + fine * .0009 + flake * .0014 - .004 * ss(.08, .3, wear) + (L - R) * per(ids, r.normal(0, .004, n)) + (T - B) * per(ids, r.normal(0, .005, n)) + per(ids, r.normal(0, .002, n)))
    P, Rr = scatter(9, metres, 808); _, d = cells(P, Rr * 0, metres, .001, (noise(12, octaves=5, seed=809) * .12, noise(12, octaves=5, seed=810) * .12)); ck = (1 - ss(.0006, .0026, d)) * ss(-.1, .1, noise(3, seed=811)); H -= ck * .004 * m
    earth = .0015 + .0018 * noise(30, octaves=3, seed=812) + .0004 * white(813, 1.1) - .02 * ss(.012, .035, q); hard = ss(-.0006, .0012, H - earth) * m; H = np.maximum(H, earth)
    pal = np.array([hexc(x) for x in ["#857d6d", "#777165", "#8c8371", "#7d7970", "#908672", "#706c64"]]); c = (pal[r.integers(0, len(pal), n)] * r.uniform(.86, 1.08, (n, 1)))[ids].astype(np.float32); c *= (1 + .12 * slab + .10 * fine + .04 * white(814, .8))[..., None]
    c = mix(c, hexc("#5a4d3d"), ss(-.2, .6, noise(5, octaves=6, seed=815, gain=.62)) * .52); c = mix(c, hexc("#b1a792"), ss(.1, .35, wear) * ss(-.2, .4, slab) * .25); c = mix(c, hexc("#4a3f33"), (1 - ss(.0, .06, wear)) * .50); c = mix(c, hexc("#3b3127"), ck * .7)
    e = ramp(.5 + .5 * noise(30, octaves=4, seed=816, gain=.6), [(0, "#3b3025"), (1, "#75644e")]); c = mix(e, c, hard); mo = ss(.1, .4, noise(6, octaves=4, seed=817)) * (1 - hard); c = mix(c, hexc("#4d5429"), mo * .5)
    save(11, "flags", c, H, np.where(hard > .5, .80 - .22 * ss(.08, .28, wear) + .10 * fine, .95), metres, bump=1.1, reach=.04, shade=.5)


def boards():
    metres = 2.0; r = np.random.default_rng(51); wob = noise(3, 8, octaves=2, seed=900) * .0042
    ids, L, R, T, B, row, blocks = courses([1, .86, 1.12, 1, .84, 1.08, .94, 1.14], (1.99, 2.01), metres, 901, .3, (0 * wob, wob), (.25, .75, 1.25, 1.75)); n = len(blocks); X, Y = coords(); ox, oy = per(ids, r.random(n)), per(ids, r.random(n))
    kn = [(*r.random(2), r.uniform(.006, .017)) for _ in range(20)]
    psi, ring, k, core, near, streak, hair, band = grain(kn, metres, 910, .010, 150, 2)
    x = X + ox; y = psi + oy                                 # every board cut from another tree
    ring = noise(1, 170, octaves=2, seed=920, x=x, y=y); streak = noise(3, 330, octaves=3, seed=921, x=x, y=y, gain=.6); band = noise(2, 34, octaves=3, seed=922, x=x, y=y, gain=.6); hair = noise(14, 850, seed=923, x=x, y=y)
    wide = T + B; q = np.minimum(np.minimum(T, B) - .0016 - .0022 * ss(-.2, .8, noise(9, 24, octaves=4, seed=924)) - .010 * ss(.45, .8, noise(12, 40, octaves=3, seed=940)), np.minimum(L, R) - .0010); m = ss(-.0004, .0012, q); edge = 1 - ss(0, .007, q)
    cup = ((T - B) / wide) ** 2; lift = per(ids, r.normal(0, .0011, n)); ck = checks(Y * 0 + psi, 930, 26, (.05, .35), (.0005, .0022), metres); end = np.exp(-np.minimum(L, R) / .05)
    H = m * (.010 + lift + cup * per(ids, r.normal(.0004, .0009, n)) - edge * .0022 + ring * .00028 + streak * .00034 + hair * .00008 + near * .0011 * (1 - k)) - ck * m * .004; trod = ss(-.25, .55, noise(3, octaves=3, seed=931)); H += m * noise(9, octaves=3, seed=932) * .0009
    heart = ramp(.5 + .32 * ring + .30 * streak + .30 * band, [(0, "#4a3826"), (.35, "#69523a"), (.65, "#836a4c"), (1, "#9b8261")]); grey = ramp(.5 + .3 * ring + .42 * streak + .2 * band, [(0, "#4f463b"), (.4, "#73685a"), (.7, "#8b8070"), (1, "#a2968a")])
    c = mix(heart, grey, np.clip(per(ids, r.uniform(.45, .85, n)) + .25 * noise(5, octaves=3, seed=933), 0, 1)) * per(ids, r.uniform(.82, 1.02, n))[..., None]; c *= (1 + .08 * hair + .035 * white(934, .7))[..., None]
    c = mix(c, hexc("#3a2818"), k * .78); c = mix(c, hexc("#4a3521"), np.clip(near - k, 0, 1) * .28); c = mix(c, hexc("#4a3b2b"), ss(-.25, .6, noise(4, octaves=6, seed=935, gain=.62)) * .62 * (1 - trod * .55)); c = mix(c, hexc("#a08a6b"), trod * .14)
    scr = brush(noise(3, seed=936) * .8 + .2, 60, 937, .6); c *= (1 + .018 * scr * trod)[..., None]; H -= np.clip(scr - 1.6, 0, 2) * .00012 * trod; c = mix(c, hexc("#2c2118"), edge * .42); c = mix(c, hexc("#1a130d"), ck * .8)
    joist = (X * metres + .25) % .5 - .25; c = mix(c, hexc("#2f251b"), ss(.25, .8, noise(3, 5, octaves=6, seed=941, gain=.65)) * .5)
    side = .018 * np.where(joist > 0, 1, -1) * (np.minimum(L, R) < .05)                       # nailed to the joists, two to a board
    for b in (T, B):
        d = np.sqrt((joist - side) ** 2 + (b - .05 - per(ids, r.uniform(-.012, .012, n))) ** 2) + noise(120, seed=938) * .0006; head = 1 - ss(.0042, .0056, d); c = mix(c, hexc("#2b1f17"), (1 - ss(.005, .016, d)) * .40); c = mix(c, hexc("#4a4139") * (1 + .2 * noise(200, seed=939))[..., None], head); H = H - head * .0012
    c = mix(hexc("#120d09"), c, m); save(5, "boards", c, H, np.clip(.78 - .24 * trod * (1 - edge) + .10 * edge + .05 * streak, .3, 1) * m + .95 * (1 - m), metres, bump=1.3, reach=.02, shade=.5)
