"""Plaster, field stone, cut stone, brick, rock."""
from skins_base import *


def _plaster(seed, metres=3.0):
    """The sound coat: colour, height, roughness."""
    X, Y = coords()
    # a hand with a float: short curved sweeps laid over each other
    turn = noise(5, seed=seed, octaves=2) * 1.9 + .35
    sweep = brush(turn, 60, seed + 1, 1.6); fine = brush(turn + noise(9, seed=seed + 5) * .5, 26, seed + 2, .7)
    sweeps = blur(sweep, 1.2) * ss(-.3, .5, noise(7, seed=seed + 3, octaves=2))
    swell = noise(3, octaves=3, seed=seed + 4, gain=.45); lumps = noise(24, octaves=3, seed=seed + 6)
    grit = white(seed + 7, .8); pits = ss(2.35, 3.3, white(seed + 8, 1.7)) * ss(-.25, .35, noise(11, seed=seed + 9, octaves=2))
    h = swell * .0085 + lumps * .0013 + sweeps * .00040 + fine * .00008 + grit * .00012 - pits * .0016
    # coats laid on other days: each patch a hair proud, its own shade
    a = noise(4, octaves=4, seed=seed + 10, gain=.55); patch = ss(.20, .235, a); b = noise(3, 5, octaves=5, seed=seed + 11, gain=.5); patch2 = ss(.30, .325, b)
    h += patch * .0009 + patch2 * .0007
    # hair cracks: edges of big wandering cells, only here and there
    P, R = scatter(20, metres, seed + 12, (1, 1.9)); bend = (noise(14, octaves=4, seed=seed + 13) * .10, noise(14, octaves=4, seed=seed + 14) * .10)
    ids, d = cells(P, R ** 2 * .3, metres, .002, bend); there = ss(.0, .35, noise(4, octaves=2, seed=seed + 15))
    P2, R2 = scatter(150, metres, seed + 16, (1, 2)); b2 = (noise(30, octaves=3, seed=seed + 17) * .035, noise(30, octaves=3, seed=seed + 18) * .035)
    _, d2 = cells(P2, R2 ** 2 * .3, metres, .001, b2); there2 = ss(.22, .5, noise(5, octaves=2, seed=seed + 19))
    width = .0011 + .0012 * ss(-.2, .6, noise(18, seed=seed + 20))
    crack = np.maximum((1 - ss(0, 1, d / width)) * there, (1 - ss(0, 1, d2 / .0011)) * there2 * .75)
    halo = np.maximum((1 - ss(0, .016, d)) * there, (1 - ss(0, .009, d2)) * there2)
    h -= crack * .0022; h += halo * .0005 * ss(-.2, .4, noise(20, seed=seed + 21))
    # colour: lime with a little earth in it, washed several times and rained on
    c = ramp(.5 + .42 * noise(4, octaves=5, seed=seed + 22, gain=.6), [(0, "#cdbf9f"), (.35, "#d8ccb0"), (.65, "#e0d7c0"), (1, "#e6dfcd")])
    c = mix(c, hexc("#d5cbb6"), patch * .55); c = mix(c, hexc("#ddcfae"), patch2 * .5)
    c = mix(c, hexc("#b9a287"), ss(.12, .75, noise(6, octaves=5, seed=seed + 23, gain=.6)) * .34)          # damp, old stains
    c = mix(c, hexc("#c2b9a6"), ss(.0, .6, noise(9, 3, octaves=4, seed=seed + 24)) * .30)                       # grey weathering
    c = mix(c, hexc("#9e8c74"), ss(.05, .8, noise(3, octaves=6, seed=seed + 28, gain=.62)) * .42)
    c = mix(c, hexc("#efe8d8"), ss(.15, .6, noise(8, octaves=5, seed=seed + 29, gain=.6)) * .30)                  # limewash still white in places
    streak = brush(np.pi / 2 + noise(6, seed=seed + 25) * .08, 150, seed + 26, 2.2); c = mix(c, hexc("#a8977a"), ss(.4, 2.6, streak) * ss(-.1, .5, noise(4, seed=seed + 27)) * .22)
    c *= (1 + .026 * sweeps + .010 * fine + .024 * grit + .05 * lumps * .5)[..., None]
    c = mix(c, hexc("#8a7657"), halo * .16); c = mix(c, hexc("#5a4b39"), crack * .68); c = mix(c, hexc("#7d6d52"), pits * .6)
    # chopped straw and hair showing at the skin, mostly worn flush
    r = np.random.default_rng(seed + 30); m = 420; an = r.uniform(0, 6.28, m); L = r.uniform(8, 34, m)
    S = np.column_stack([r.uniform(0, N, m), r.uniform(0, N, m), np.cos(an) * L, np.sin(an) * L, r.uniform(1.0, 1.9, m), np.full(m, 1.), np.full(m, 1.), r.uniform(-4, 4, m), np.full(m, .001)])
    z, i, t, _ = straws(S, np.zeros((N, N))); st = (i >= 0) * ss(.0, .5, noise(9, seed=seed + 31)); c = mix(c, hexc("#a98d58"), blur(st, .6) * .5); h += blur(st, .7) * .0004
    speck = ss(2.7, 3.6, white(seed + 32, 1.1)); c = mix(c, hexc("#6d5c45"), speck * .55)
    rough = .90 + .05 * noise(20, octaves=3, seed=seed + 33) - .05 * ss(.3, 1.6, sweeps)
    return c, h, rough


def plaster():
    c, h, r = _plaster(100); save(0, "plaster", c, h, r, 3.0, bump=1.35, reach=.03, shade=.25)


def _field(n, metres, seed, joint, proud, sizes, k=.018, stretch=(.72, 1.0), bendy=.012, edge=.05):
    """Mixed field stones: each its own tilt, dome and grain. Returns h, mask, ids, P, d."""
    P, R = scatter(n, metres, seed, sizes, 90, stretch)
    bend = (noise(10, octaves=4, seed=seed + 1) * bendy * 2, noise(10, octaves=4, seed=seed + 2) * bendy * 2)
    ids, d = cells(P, R ** 2 * .75, metres, k, bend, stretch); r = np.random.default_rng(seed + 3)
    j = joint * (1 + .6 * noise(22, octaves=2, seed=seed + 4)); q = d - j; u, v = offsets(ids, P, metres)
    e = np.minimum(per(ids, np.clip(R * .8, .02, 1)), edge) * per(ids, r.uniform(.6, 1.3, n)); t = np.clip(q / e, 0, 1)
    dome = np.sqrt(np.maximum(1 - (1 - t) ** 2, 0)); tilt = u * per(ids, r.normal(0, .10, n)) + v * per(ids, r.normal(0, .10, n))
    size = per(ids, np.clip(R / R.max(), .3, 1)); h = dome * proud * (.55 + .45 * size) * per(ids, r.uniform(.65, 1.2, n)) + tilt * ss(0, .5, t)
    return h, q, t, ids, P, R, u, v, r


def rubble():
    metres, n = 2.4, 150
    h, q, t, ids, P, R, u, v, r = _field(n, metres, 211, .0060, .021, (1, 4.2), .0065, (.62, 1.0), .018, .020)
    m = ss(-.0015, .0045, q)
    lay = per(ids, r.uniform(-.5, .5, n)); X, Y = coords()
    # bedding inside each stone, chips along edges, a fine rough skin
    bed = noise(9, 26, octaves=4, seed=220, x=X + per(ids, r.random(n)), y=Y + X * 0 + per(ids, r.random(n)))
    rock = noise(26, octaves=5, seed=221, gain=.58, x=X + per(ids, r.random(n)), y=Y + per(ids, r.random(n))); facets = noise(17, octaves=2, seed=222, ridged=True)
    skin = white(223, .9); h = h + m * (bed * .0045 + rock * .0036 + facets * .0042 + skin * .00022)
    # lime mortar, squeezed out, raked by rain
    mo = .0085 + .0075 * noise(7, octaves=4, seed=224) + .0016 * white(225, 1.3) * .5 + .0016 * noise(90, octaves=2, seed=226)
    H = np.where(h * m > mo, h * m, mo); hard = ss(-.0006, .0016, h * m - mo) * m
    pal = np.array([hexc(x) for x in ["#8d8576", "#7f786b", "#978c78", "#747067", "#9d9482", "#87796a", "#7b766d", "#93877a", "#9a8d77", "#716b60", "#8f8b81", "#827565"]])
    base = pal[r.integers(0, len(pal), n)] * r.uniform(.88, 1.10, (n, 1)); c = base[ids].astype(np.float32)
    c = c * (1 + .13 * rock + .10 * bed + .045 * skin)[..., None]
    c = mix(c, hexc("#b0a48c"), ss(.25, .8, bed * .6 + rock * .6 + lay * .3) * .35); c = mix(c, hexc("#5a4d3d"), ss(.1, .7, noise(12, octaves=4, seed=227)) * .30)
    c = mix(c, hexc("#8a6a44"), ss(.35, .8, noise(16, octaves=4, seed=228) + lay * .5) * .30)          # iron in the stone
    li = ss(.30, .42, noise(26, octaves=5, seed=229, gain=.62) + .25 * noise(5, seed=230)); li2 = ss(.40, .5, noise(34, octaves=4, seed=231, gain=.6) + .2 * noise(4, seed=232))
    c = mix(c, hexc("#aeb09c"), li * .55); c = mix(c, hexc("#a08e3e"), li2 * .38)
    cm = ramp(.5 + .5 * noise(20, octaves=5, seed=233, gain=.65), [(0, "#7c6f59"), (.5, "#a3977e"), (1, "#beb39b")]) * (1 + .07 * white(234, .9))[..., None]
    c = mix(cm, c, hard); foot = 1 - ss(0, .012, np.abs(q)); c = mix(c, hexc("#4b4132"), foot * .34 * ss(-.3, .5, noise(10, octaves=3, seed=235)))
    moss = ss(.28, .6, noise(9, octaves=4, seed=236, gain=.6)) * (1 - ss(.0, .5, t)); c = mix(c, hexc("#4c5426"), moss * .55); H = H + moss * .002 * (1 + .5 * white(237, 1.5))
    save(2, "rubble", c, H, .88 + .07 * rock - .06 * hard, metres, bump=.95, reach=.05, shade=.5)


def _worn_edge(seed, much=.05):
    """Where the plaster has let go: 0 sound .. 1 gone, with ragged edges, and how far inside (m-ish)."""
    f = noise(3, octaves=3, seed=seed, gain=.5) + .30 * noise(14, octaves=5, seed=seed + 1, gain=.6) - (.12 - much); return ss(-.004, .010, f), f


def plaster_worn():
    metres = 3.0; pc, ph, pr = _plaster(150); gone, f = _worn_edge(160, .0); r = np.random.default_rng(161); X, Y = coords(); second = ss(.0, .012, f - .20 + .12 * noise(9, octaves=4, seed=162))       # deeper still: the daub gone too
    # daub: clay, dung and chopped straw, cracked as it dried
    P, R = scatter(210, metres, 163, (1, 2)); _, d = cells(P, R ** 2 * .3, metres, .003, (noise(18, octaves=4, seed=164) * .05, noise(18, octaves=4, seed=165) * .05)); ck = 1 - ss(.0006, .0035, d); dh = noise(9, octaves=5, seed=166, gain=.55) * .0060 + noise(60, octaves=3, seed=167) * .0010 - ck * .005 + white(168, 1.0) * .0002
    m = 5200; an = r.uniform(0, 6.28, m); L = r.uniform(.012, .055, m) * N / metres; S = np.column_stack([r.uniform(0, N, m), r.uniform(0, N, m), np.cos(an) * L, np.sin(an) * L, r.uniform(.9, 1.9, m), np.zeros(m), np.zeros(m), r.uniform(-4, 4, m), np.full(m, .0014)]); z, i, _, _ = straws(S, np.zeros((N, N))); st = i >= 0; dh += np.where(st, z, 0)
    dc = ramp(.5 + .5 * noise(8, octaves=6, seed=169, gain=.62), [(0, "#5f5040"), (.4, "#7a6853"), (.75, "#907d65"), (1, "#a4927a")]); dc = np.where(st[..., None], mix(dc, hexc("#ab9669"), per(np.maximum(i, 0), r.uniform(.15, .75, m))), dc); dc = mix(dc, hexc("#3b2b1c"), ck * .75); dc *= (1 + .07 * white(170, .9))[..., None]
    # laths behind it: split hazel, woven roughly level
    lath = (Y + noise(4, 6, octaves=4, seed=171) * .012) * 64; row = np.floor(lath).astype(int) % 64; q = (lath % 1 - .5 + r.uniform(-.10, .10, 64)[row]) * 2 / r.uniform(.98, 1.25, 64)[row]; lz = np.where(np.abs(q) < .74, np.sqrt(np.clip(1 - (q / .74) ** 2, 0, 1)) * .013, -.012) + np.cos(X * 6.283 * 6 + row * np.pi + noise(3, 9, seed=173) * 2) * .006; lg = noise(3, 500, octaves=2, seed=172); lc = ramp(np.clip(r.random(64)[row] + .2 * lg, 0, 1), [(0, "#4e3f30"), (.5, "#6e5b46"), (1, "#8b765c")]) * (1 + .12 * lg)[..., None]; lc = mix(lc, hexc("#120d08"), (np.abs(q) > .74) * .9)
    inner = np.where(second[..., None] > .5, lc, dc); ih = -.015 + dh * (1 - second) + second * (-.012 + lz * .75); c = mix(pc, inner, gone); near = (1 - ss(0, .10, np.abs(f))); c = mix(c, hexc("#efe7d6"), near * (1 - gone) * .30); sh = ss(.0, .05, f) * (1 - ss(.05, .16, f)); c = mix(c, hexc("#5a4632"), (gone * (1 - ss(.0, .05, f))) * .45); c = mix(c, hexc("#a48c66"), (1 - gone) * (1 - ss(-.16, .0, f) * 0) * ss(-.25, -.02, f) * .20)
    h = (ph + .003 * near) * (1 - gone) + ih * gone; save(1, "plaster_worn", c, h, pr * (1 - gone) + .95 * gone, metres, bump=1.0, reach=.045, shade=.45)


def ashlar():
    metres = 2.4; bend = (noise(6, octaves=4, seed=180) * .010, noise(6, octaves=4, seed=181) * .009); ids, L, R, T, B, row, blocks = courses([.42, .36, .46, .38, .40, .38], (.42, .86), metres, 182, .11, bend); n = len(blocks); r = np.random.default_rng(183); X, Y = coords(); ox, oy = per(ids, r.random(n)), per(ids, r.random(n))
    raw = np.minimum(np.minimum(L, R), np.minimum(T, B)); chipn = noise(16, octaves=4, seed=184, gain=.55); q = inset(L, R, T, B, .016) - .004 - .016 * ss(.25, .75, chipn) - .003 * noise(40, octaves=2, seed=185); m = ss(-.0012, .0035, q); t = np.clip(q / .013, 0, 1); dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    face = noise(6, octaves=6, seed=186, gain=.52, x=X + ox, y=Y + oy); rock = noise(50, octaves=4, seed=187, gain=.6, x=X + ox, y=Y + oy); ang = per(ids, r.choice([.7, -.75, .55, -.9], n)); tool = brush(ang + noise(5, seed=188) * .2, 46, 189, 2.4) * ss(-.1, .5, noise(5, octaves=2, seed=190)); pit = ss(1.3, 2.8, white(191, 2.6)) * ss(-.1, .5, noise(7, octaves=3, seed=192))
    H = m * (dome * .011 + face * .0050 + rock * .0011 + tool * .00045 - pit * .0028 + per(ids, r.normal(0, .0022, n)) + (L - R) * per(ids, r.normal(0, .005, n)) + (T - B) * per(ids, r.normal(0, .007, n))); mo = .0035 + .0030 * noise(12, octaves=4, seed=193) + .0005 * white(194, 1.2) + .0010 * noise(80, octaves=2, seed=195); hard = ss(-.0006, .0014, H - mo) * m; H = np.maximum(H, mo)
    pal = np.array([hexc(x) for x in ["#a39a88", "#968d7b", "#ada390", "#8d8678", "#a89b83", "#9b9486"]]); c = (pal[r.integers(0, len(pal), n)] * r.uniform(.88, 1.06, (n, 1)))[ids].astype(np.float32); c *= (1 + .16 * face + .09 * rock + .02 * tool + .035 * white(196, .8))[..., None]; c = mix(c, hexc("#8a7350"), ss(.1, .7, noise(7, 12, octaves=5, seed=197, gain=.6)) * .26); c = mix(c, hexc("#5f594d"), ss(.05, .75, noise(3, octaves=6, seed=198, gain=.62)) * .42); c = mix(c, hexc("#4c4437"), pit * .5)
    drip = brush(np.pi / 2, 200, 199, 3.0); c = mix(c, hexc("#4f4a40"), ss(.6, 2.6, drip) * ss(-.1, .5, noise(4, seed=200)) * .32); li = noise(22, octaves=6, seed=201, gain=.66) + .3 * noise(3, seed=202); c = mix(c, hexc("#bcbaa6"), ss(.34, .44, li) * .55); c = mix(c, hexc("#a58f3f"), ss(.42, .5, noise(30, octaves=5, seed=203, gain=.66) + .25 * noise(3, seed=204)) * .42)
    cm = ramp(.5 + .5 * noise(20, octaves=5, seed=205, gain=.65), [(0, "#6b604e"), (.5, "#8c806a"), (1, "#a89c84")]) * (1 + .07 * white(206, .9))[..., None]; c = mix(cm, c, hard); c = mix(c, hexc("#443b2e"), (1 - ss(.002, .014, np.abs(q))) * .38); mo_ = ss(.15, .5, noise(6, octaves=5, seed=207, gain=.6)) * (1 - ss(0, .02, q)); c = mix(c, hexc("#4f5729"), mo_ * .5); H += mo_ * .0014
    save(3, "ashlar", c, H, np.clip(.87 + .06 * rock, 0, 1), metres, bump=1.15, reach=.035, shade=.5)


def brick():
    metres = 1.6; bend = (noise(8, octaves=3, seed=250) * .005, noise(8, octaves=3, seed=251) * .005); ids, L, R, T, B, row, blocks = courses([1] * 20, (.19, .27), metres, 252, .055, bend); n = len(blocks); r = np.random.default_rng(253); X, Y = coords(); ox, oy = per(ids, r.random(n)), per(ids, r.random(n))
    q = inset(L, R, T, B, .008) - .0050 - .006 * ss(.3, .8, noise(26, octaves=3, seed=254)) - .0020 * noise(50, octaves=2, seed=255); m = ss(-.0008, .0022, q); t = np.clip(q / .007, 0, 1); dome = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); f = noise(12, octaves=5, seed=256, gain=.55, x=X + ox, y=Y + oy); g = noise(70, octaves=3, seed=257); spall = per(ids, r.random(n) < .10) * ss(-.1, .1, f)
    H = m * (dome * .0060 + f * .0024 + g * .0006 + per(ids, r.normal(0, .0016, n)) + (L - R) * per(ids, r.normal(0, .010, n)) - spall * .005); mo = .0015 + .0022 * noise(12, octaves=4, seed=258) + .0004 * white(259, 1.2); hard = ss(-.0005, .0010, H - mo) * m; H = np.maximum(H, mo)
    pal = np.array([hexc(x) for x in ["#7c5344", "#85604f", "#724c40", "#8d6854", "#6d5047", "#80584a", "#94725d", "#664c44"]]); c = (pal[r.integers(0, len(pal), n)] * r.uniform(.86, 1.10, (n, 1)))[ids].astype(np.float32); c *= (1 + .18 * f + .08 * g + .04 * white(260, .8))[..., None]; c = mix(c, hexc("#a97f62"), spall * .5); c = mix(c, hexc("#4a3d36"), ss(-.1, .7, noise(4, octaves=6, seed=261, gain=.62)) * .58); c = mix(c, hexc("#c4b8a4"), ss(.25, .7, noise(9, octaves=6, seed=262, gain=.66)) * .30)
    cm = ramp(.5 + .5 * noise(30, octaves=5, seed=263, gain=.65), [(0, "#7a6f5d"), (.5, "#9f937d"), (1, "#bcb098")]) * (1 + .07 * white(264, .9))[..., None]; c = mix(cm, c, hard); c = mix(c, hexc("#40352a"), (1 - ss(.0, .006, np.abs(q))) * .28); save(12, "brick", c, H, np.clip(.88 + .06 * g, 0, 1), metres, bump=1.25, reach=.02, shade=.45)


def rock():
    metres = 3.0; X, Y = coords(); w = lambda k, a, sd: (noise(k, octaves=4, seed=sd) * a, noise(k, octaves=4, seed=sd + 1) * a)
    H = noise(3, octaves=4, seed=270, gain=.5) * .060 + facets(26, metres, 272, .30, .9, w(5, .10, 280)) + facets(150, metres, 273, .30, .8, w(9, .045, 282)) * .75 + facets(900, metres, 274, .28, .8, w(20, .016, 284)) * .7
    bed = noise(2, 11, octaves=5, seed=271, gain=.58, y=Y + noise(3, octaves=2, seed=286) * .05); led = np.floor(bed * 5) + ss(.72, 1., (bed * 5) % 1); H += led * .012                     # beds weathered into ledges
    P, R = scatter(12, metres, 275, (1, 2)); _, d = cells(P, R * 0, metres, .001, (noise(7, octaves=5, seed=287) * .22, noise(7, octaves=5, seed=288) * .22)); cw = .004 + .012 * ss(-.1, .7, noise(5, octaves=2, seed=289)); ck = (1 - ss(0, 1, d / cw)) * ss(-.15, .15, noise(3, octaves=2, seed=290)); H -= ck * .030
    H = blur(H, 1.6); fine = noise(50, octaves=5, seed=291, gain=.62); pit = ss(1.5, 3., white(299, 2.6)) * ss(-.2, .4, noise(6, octaves=3, seed=300)); H += fine * .0042 + white(292, 1.0) * .0003 - pit * .003; rel = H - blur(H, 50)
    c = ramp(.5 + .42 * noise(4, 9, octaves=6, seed=293, gain=.62) + 6 * np.clip(rel, -.03, .03), [(0, "#57524a"), (.35, "#746e64"), (.65, "#8d867a"), (1, "#a9a294")]); c *= (1 + .13 * fine + .05 * white(294, .8))[..., None]
    c = mix(c, hexc("#8a7050"), ss(.05, .6, noise(4, 9, octaves=6, seed=295, gain=.62)) * .30); c = mix(c, hexc("#38322a"), np.clip(ss(.004, .04, -rel) * .42 + ck * .7 + pit * .4, 0, 1)); li = noise(12, octaves=6, seed=296, gain=.66) + .3 * noise(3, seed=297); c = mix(c, hexc("#b5b5a2"), ss(.24, .36, li) * ss(-.02, .01, rel) * .6); c = mix(c, hexc("#a18c40"), ss(.36, .46, noise(19, octaves=5, seed=301, gain=.66) + .25 * noise(4, seed=302)) * .4)
    c = mix(c, hexc("#4c5530"), ss(.16, .5, noise(4, octaves=6, seed=298, gain=.62)) * .50); save(13, "rock", c, H, np.clip(.88 + .07 * fine, 0, 1), metres, bump=.9, reach=.10, shade=.5)
