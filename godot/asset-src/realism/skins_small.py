"""Small things: cloth, metal, straw, basket, bark, leather, and the plain ones that get tinted."""
from skins_base import *


def linen():
    metres = .4; n = 150; X, Y = coords(); wx = noise(6, octaves=3, seed=1000) * .0022; wy = noise(6, octaves=3, seed=1001) * .0022; x = (X + wx) * n; y = (Y + wy) * n; r = np.random.default_rng(1002)
    tx, ty = r.uniform(.94, 1.24, n), r.uniform(.94, 1.24, n); i = np.floor(x).astype(int) % n; j = np.floor(y).astype(int) % n; slub_x = 1 + .30 * noise(n, 9, octaves=2, seed=1003); slub_y = 1 + .30 * noise(9, n, octaves=2, seed=1004)
    a = (x % 1 - .5) * 2 / (tx[i] * slub_x * .92); b = (y % 1 - .5) * 2 / (ty[j] * slub_y * .92); over = ((i + j) % 2) * 2 - 1; bow = np.cos((y % 1 - .5) * np.pi) * over; bow2 = -np.cos((x % 1 - .5) * np.pi) * over
    warp = np.where(np.abs(a) < 1, np.sqrt(np.clip(1 - a * a, 0, 1)) + bow * .55, -1.2); weft = np.where(np.abs(b) < 1, np.sqrt(np.clip(1 - b * b, 0, 1)) + bow2 * .55, -1.2); H = np.maximum(warp, weft); twist = np.sin((np.where(warp > weft, y * 2.6 + x * 1.2, x * 2.6 + y * 1.2)) * 6.283)
    fuzz = white(1005, 1.0); th = np.where(warp > weft, tx[i], ty[j]); c = mix(hexc("#8f8672"), hexc("#e2dac6"), ss(-1.1, 1.1, H)) * (.93 + .07 * th)[..., None]; c *= (1 + .035 * twist + .04 * fuzz + .05 * noise(5, octaves=4, seed=1006))[..., None]; c = mix(c, hexc("#b8a98b"), ss(.1, .7, noise(4, octaves=5, seed=1007, gain=.6)) * .30)
    save(34, "linen", c, H * .00055 + noise(5, octaves=2, seed=1008) * .0018 + fuzz * .00004, .95, metres, bump=.8, reach=.004, shade=.4)


def iron():
    metres = .8; P, R = scatter(420, metres, 1100, (1, 1.8)); ids, d = cells(P, R ** 2 * .3, metres, .006, (noise(14, octaves=2, seed=1101) * .008, noise(14, octaves=2, seed=1102) * .008)); r = np.random.default_rng(1103); u, v = offsets(ids, P, metres)
    H = blur(-np.minimum(d, .012) * .045 + (u * per(ids, r.normal(0, .020, len(P))) + v * per(ids, r.normal(0, .020, len(P)))), 13) + noise(6, octaves=3, seed=1104) * .0010; scale = noise(30, octaves=5, seed=1105, gain=.62); pit = ss(1.6, 3.0, white(1106, 1.8)) * ss(-.2, .4, noise(8, octaves=3, seed=1107)); H += scale * .00022 - pit * .0005
    c = ramp(.5 + .5 * scale, [(0, "#2e2d2d"), (.5, "#454443"), (1, "#5d5b59")]); rub = ss(.0002, .0016, H - blur(H, 24)); c = mix(c, hexc("#8c8984"), rub * .45); rust = ss(.02, .42, noise(9, octaves=6, seed=1108, gain=.66) + pit * .4 - rub * .3); rc = ramp(.5 + .5 * noise(40, octaves=5, seed=1109, gain=.65), [(0, "#3a271d"), (.5, "#5e402e"), (1, "#7c563c")]); c = mix(c, rc, rust * .62); H += rust * .00012 * white(1110, 1.0); c *= (1 + .05 * white(1111, .8))[..., None]
    save(35, "iron", c, H, np.clip(.50 + .10 * scale + .38 * rust - .16 * rub, .2, 1), metres, bump=1.6, reach=.012, shade=.3)


def brass():
    metres = .8; H = noise(5, octaves=3, seed=1200) * .0012; P, R = scatter(260, metres, 1201, (1, 1.5)); ids, d = cells(P, R ** 2 * .3, metres, .01); H += blur(np.minimum(d, .018) * -.022, 14); scr = brush(noise(4, octaves=2, seed=1202) * 2.4, 110, 1203, .5); s2 = brush(noise(3, octaves=2, seed=1204) * 2.4 + 1.3, 70, 1205, .5); H += (np.minimum(scr, 0) + np.minimum(s2, 0)) * .00003
    dull = ss(-.2, .6, noise(6, octaves=6, seed=1206, gain=.62)); c = ramp(.5 + .25 * noise(8, octaves=4, seed=1207), [(0, "#c9c5bb"), (1, "#ece9e0")]); c = mix(c, hexc("#8a8372"), dull * .52); spot = ss(1.9, 3.1, white(1208, 2.4)); c = mix(c, hexc("#57503f"), spot * .5); c *= (1 + .022 * scr + .02 * s2)[..., None]; low = ss(.0, -.0010, H - blur(H, 20)); c = mix(c, hexc("#6b6250"), low * .5)
    save(36, "brass", c, H, np.clip(.26 + .26 * dull + .25 * spot + .04 * np.abs(scr), .12, .9), metres, bump=1.3, reach=.01, shade=.25)


def straw():
    metres = .8; r = np.random.default_rng(1300); px = N / metres; S = []
    for k in range(4): m = 2300; a = r.normal(k * .8, .9, m); L = r.uniform(.05, .22, m) * px; z = -.012 + k * .005 + r.uniform(0, .006, m); S.append(np.column_stack([r.uniform(0, N, m), r.uniform(0, N, m), np.cos(a) * L, np.sin(a) * L, r.uniform(2.6, 6.2, m), z, z + r.normal(0, .004, m), r.normal(0, 14, m), np.full(m, .0022)]))
    S = np.concatenate(S); z, i, t, a = straws(S, np.full((N, N), -.02)); i = np.maximum(i, 0); q = per(i, r.random(len(S))); c = ramp(q, [(0, "#8b7343"), (.3, "#ab9159"), (.7, "#c9b076"), (1, "#dccb98")]); fib = noise(300, 300, octaves=1, seed=1301); c *= (1 - .30 * np.abs(a) ** 2.2 + .06 * np.sin(a * 9) + .03 * fib)[..., None]
    c = mix(c, hexc("#3d2f1a"), (1 - ss(-.014, .002, z)) * .8); node = np.exp(-((t * 3.2) % 1 - .5) ** 2 / .0012); c = mix(c, hexc("#8a6c3a"), node * .5); c = mix(c, hexc("#8f8a70"), ss(.1, .7, noise(4, octaves=4, seed=1302)) * .25); save(37, "straw", c, z, .82, metres, bump=.75, reach=.012, shade=.55)


def wicker():
    metres = .4; nx, ny = 10, 40; X, Y = coords(); x = X * nx; y = (Y + noise(5, 6, octaves=2, seed=1400) * .006) * ny; r = np.random.default_rng(1401); j = np.floor(y).astype(int) % ny; i = np.floor(x).astype(int) % nx; b = (y % 1 - .5) * 2 / r.uniform(.86, 1.06, ny)[j]
    wave = np.cos((x - .5) * np.pi) * np.where(j % 2 == 0, 1, -1); rod = np.sqrt(np.clip(1 - b * b, 0, 1)) * .0040 + wave * .0036; rod = np.where(np.abs(b) < 1, rod, -.012); a = (x % 1 - .5) * 2 / .30; stake = np.where(np.abs(a) < 1, np.sqrt(np.clip(1 - a * a, 0, 1)) * .0042, -.02); H = np.maximum(rod, stake); top = rod > stake
    split = noise(3, 900, octaves=1, seed=1402) * .5 + noise(14, 420, octaves=2, seed=1403) * .5; bark_ = noise(6, 60, octaves=4, seed=1404, y=Y + X * 0); q = r.random(ny)[j] * .7 + .3 * (.5 + .5 * noise(5, 32, octaves=2, seed=1405)); c = ramp(q, [(0, "#5c4a36"), (.4, "#7a654a"), (.8, "#957e5e"), (1, "#a99473")]); c = np.where(top[..., None], c, hexc("#6c5840") * (1 + .1 * noise(400, 6, octaves=2, seed=1406))[..., None]); c *= (1 + .10 * split + .08 * bark_ + .03 * white(1407, .8))[..., None]
    c = mix(c, hexc("#2a1d11"), (1 - ss(-.004, .0025, H)) * .75); c = mix(c, hexc("#c4b08c"), ss(.0065, .0088, H) * .22); c = mix(c, hexc("#6f6554"), ss(.0, .7, noise(4, octaves=4, seed=1408)) * .28); save(38, "wicker", c, H + split * .00012, .72 - .10 * ss(.006, .0085, H), metres, bump=.8, reach=.010, shade=.55)


def bark():
    metres = 1.0; X, Y = coords(); bend = noise(4, octaves=3, seed=1500) * .035 + noise(12, octaves=2, seed=1501) * .010; P, R = scatter(80, metres, 1502, (1, 2.4), 60, (1.0, .24)); ids, d = cells(P, R ** 2 * .4, metres, .006, (bend + noise(30, octaves=3, seed=1503) * .012, noise(16, octaves=2, seed=1504) * .03), (1.0, .24)); r = np.random.default_rng(1505)
    plate = ss(.0, .0095, d - .0002); flakes = noise(26, 9, octaves=5, seed=1506, gain=.6, x=X + bend); fib = noise(150, 10, octaves=3, seed=1507, x=X + bend); H = plate * .0075 * per(ids, r.uniform(.7, 1.2, len(P))) + flakes * .0035 * plate + fib * .0011 + white(1508, 1.0) * .00016
    c = ramp(.5 + .4 * flakes + .25 * fib, [(0, "#4a4036"), (.4, "#6c6153"), (.7, "#877b6b"), (1, "#a09584")]); c = mix(c, hexc("#3a2f25"), (1 - plate) * .52); c = mix(c, hexc("#6b4e35"), ss(.05, .5, flakes) * (1 - ss(.4, 1, plate)) * .4); li = noise(9, octaves=6, seed=1509, gain=.66); c = mix(c, hexc("#98a08a"), ss(.14, .3, li) * plate * .5); c = mix(c, hexc("#5a6630"), ss(.05, .5, noise(4, octaves=5, seed=1510)) * .38); c *= (1 + .06 * white(1511, .8))[..., None]
    c, H = c.transpose(1, 0, 2), H.T                                     # a trunk's length runs along u, like the grain of every other wood
    save(39, "bark", c, H, .93, metres, bump=.9, reach=.022, shade=.36)


def leather():
    metres = .5; P, R = scatter(900, metres, 1600, (1, 1.8), 30); wrink = noise(6, 9, octaves=4, seed=1601, ridged=True); n1 = noise(130, octaves=3, seed=1602, ridged=True); H = noise(4, octaves=3, seed=1603) * .0014 + wrink * .0003 + n1 * .00016 + white(1604, 1.2) * .00003; crease = ss(.86, 1.0, noise(9, 13, octaves=2, seed=1610, ridged=True, x=coords()[0] + noise(7, octaves=3, seed=1611) * .02)) * ss(-.1, .5, noise(4, octaves=2, seed=1612)); H -= crease * .0004; c = ramp(.5 + .5 * noise(5, octaves=6, seed=1605, gain=.6), [(0, "#46362a"), (.4, "#5e4838"), (.7, "#745b48"), (1, "#8c7159")]); c *= (1 + .10 * n1 + .03 * white(1606, .8))[..., None]
    wear = ss(.1, .6, noise(5, octaves=5, seed=1607, gain=.62)); c = mix(c, hexc("#a08a6e"), wear * .28); c = mix(c, hexc("#2b1f17"), crease * .4); scr = brush(noise(3, octaves=2, seed=1608) * 3, 90, 1609, .5); c *= (1 + .025 * scr)[..., None]; save(40, "leather", c, H, np.clip(.52 + .22 * wear + .10 * crease - .06 * n1, .3, 1), metres, bump=1.4, reach=.006, shade=.3)


def smooth():
    metres = 1.0; a = noise(5, octaves=6, seed=1700, gain=.55); b = noise(24, octaves=4, seed=1701); speck = ss(2.6, 3.6, white(1702, 1.6)); c = ramp(.5 + .5 * a, [(0, "#c9c4b8"), (.5, "#d8d4ca"), (1, "#e4e1d9")]); c *= (1 + .025 * b + .015 * white(1703, .8))[..., None]; c = mix(c, hexc("#8f8674"), speck * .35); H = a * .0012 + b * .00022 + noise(90, octaves=2, seed=1704) * .00005; save(41, "smooth", c, H, np.clip(.50 + .10 * a + .06 * b + .2 * speck, 0, 1), metres, bump=1.0, reach=.01, shade=.2)


def crust():
    metres = .5; a = noise(6, octaves=6, seed=1800, gain=.6); pores = ss(1.0, 2.6, white(1801, 3.2)) + .7 * ss(1.4, 2.8, white(1802, 1.6)); blister = ss(.15, .6, noise(26, octaves=3, seed=1803)); ck = noise(9, octaves=5, seed=1804, ridged=True, gain=.6); crack = ss(.55, .8, ck); H = a * .0016 + blister * .0006 - pores * .0007 - crack * .0009 + white(1805, .9) * .00005
    c = ramp(.5 + .5 * a, [(0, "#8a6238"), (.35, "#ab8150"), (.7, "#c7a06c"), (1, "#ddbf8f")]); c = mix(c, hexc("#6d4524"), blister * .32); c = mix(c, hexc("#e6d3ab"), crack * .45); c = mix(c, hexc("#5d3f22"), np.clip(pores, 0, 1) * .40); c = mix(c, hexc("#ece2cb"), ss(.1, .6, noise(12, octaves=5, seed=1806, gain=.65)) * .30); c *= (1 + .04 * white(1807, .8))[..., None]; save(42, "crust", c, H, np.clip(.80 + .1 * a - .12 * blister, 0, 1), metres, bump=1.2, reach=.01, shade=.35)


def paint():
    from skins_wood import grain, checks
    metres = .8; psi, ring, k, core, near, streak, hair, band = grain([(.3, .7, .010), (.75, .25, .007)], metres, 1900, .010, 90, 3); ck = checks(psi, 1910, 26, (.05, .3), (.0003, .0013), metres)
    worn = noise(9, 26, octaves=6, seed=1911, gain=.62) + .30 * streak + .22 * noise(3, octaves=2, seed=1912); bare = ss(.26, .31, worn); lip = ss(.17, .26, worn) * (1 - bare); wood = ramp(.5 + .3 * ring + .4 * streak, [(0, "#4d4337"), (.5, "#756a5a"), (1, "#978b79")])
    coat = ramp(.5 + .45 * noise(6, octaves=6, seed=1913, gain=.6), [(0, "#b3afa6"), (.5, "#cbc8c0"), (1, "#dedcd6")]); bristle = brush(noise(3, seed=1914) * .05, 200, 1915, .9); coat *= (1 + .022 * bristle + .05 * streak * .5)[..., None]; craze = ss(.80, .95, noise(60, 34, octaves=2, seed=1916, ridged=True)) * ss(-.1, .4, noise(5, octaves=2, seed=1917)); coat = mix(coat, hexc("#7d776b"), craze * .5); c = mix(coat, wood, bare); c = mix(c, hexc("#f0eee8"), lip * .25); c = mix(c, hexc("#241c14"), ck * .75); c = mix(c, hexc("#6d6353"), ss(.1, .7, noise(5, octaves=5, seed=1918, gain=.6)) * .25); c *= (1 + .025 * white(1919, .8))[..., None]
    H = (1 - bare) * .00050 + lip * .00022 + ring * .00016 + streak * .00020 + bristle * .00003 - ck * .0016 - craze * .00016 * (1 - bare); save(43, "paint", c, H, np.clip(.62 + .26 * bare + .05 * bristle, 0, 1), metres, bump=1.5, reach=.008, shade=.35)
