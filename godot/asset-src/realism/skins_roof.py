"""Roofs: thatch, courses of old tiles, and the skin of one tile or slate."""
from skins_base import *


def thatch():
    metres = 2.0; r = np.random.default_rng(31); px = N / metres; rows = 13; S = []; tone = []
    for k in range(rows):                       # each layer hides the heads of the one below it
        m = 3900; x = r.uniform(0, N, m); y1 = (k + 1) / rows * N + r.normal(0, .040, m) * px + 12 * np.sin(x / N * 6.283 * 3 + k * 2.1); L = r.uniform(.22, .46, m) * px; a = r.normal(0, .085, m)
        z1 = r.uniform(.018, .036, m) + .008 * np.sin(x / N * 6.283 * 2 + k); S.append(np.column_stack([x - np.sin(a) * L, y1 - L, np.sin(a) * L, np.cos(a) * L, r.uniform(1.6, 3.1, m), z1 - .022, z1, r.normal(0, 6, m), np.full(m, .0022)]))
    m = 420; a = r.normal(0, .5, m); L = r.uniform(.05, .2, m) * px; S.append(np.column_stack([r.uniform(0, N, m), r.uniform(0, N, m), np.sin(a) * L, np.cos(a) * L, r.uniform(1.3, 2.3, m), r.uniform(.034, .042, m), r.uniform(.036, .046, m), r.normal(0, 8, m), np.full(m, .002)]))
    S = np.concatenate(S); z, i, t, a = straws(S, np.full((N, N), -.03)); i = np.maximum(i, 0); n = len(S)
    old = ss(-.4, .5, noise(4, octaves=4, seed=301, gain=.6)); q = per(i, r.random(n))
    straw = ramp(q, [(0, "#6b5a42"), (.4, "#8d7958"), (.8, "#a8946f"), (1, "#c0ad86")]); grey = ramp(q, [(0, "#4d473f"), (.5, "#736b60"), (1, "#968d7e")]); c = mix(straw, grey, .35 + .5 * old)
    c = c * (1 - .28 * np.abs(a) ** 2)[..., None]; c = mix(c, hexc("#2e251a"), (1 - ss(-.014, .010, z)) * .65); cut = ss(.95, .995, t); c = mix(c, hexc("#d1bd8e"), cut * .5)
    X, Y = coords(); h = z + noise(5, octaves=3, seed=302) * .008; moss = ss(.18, .5, noise(6, octaves=5, seed=303, gain=.6)) * ss(-.3, .3, white(304, 3.0) * .25 + .1); c = mix(c, ramp(.5 + .3 * white(305, 1.4) * .5, [(0, "#3a4220"), (1, "#69703a")]), moss * .62); h += moss * .003
    c *= (1 + .05 * white(306, .7))[..., None]; save(6, "thatch", c, h, .92, metres, bump=.8, reach=.035, shade=.55)


def roof():
    metres = 2.4; rows, per_row = 12, 14; r = np.random.default_rng(33); bend = (noise(6, octaves=2, seed=320) * .006, noise(5, octaves=3, seed=321) * .014)
    X, Y = coords(); x = X + bend[0] / metres; y = (Y + bend[1] / metres) % 1; e = metres / rows; w = metres / per_row
    H = np.full((N, N), -1., np.float32); I = np.zeros((N, N), np.int32); V = np.zeros((N, N), np.float32); U = np.zeros((N, N), np.float32); n = rows * per_row
    jy, jw, ja, jt, jz = r.normal(0, .007, n), r.uniform(.955, .995, n), r.normal(0, .012, n), r.normal(0, .02, n), r.normal(0, .0016, n); slip = r.random(n) < .05; jy[slip] += r.uniform(.015, .05, slip.sum()); ja[slip] += r.normal(0, .06, slip.sum())
    edge = noise(60, octaves=3, seed=322) * .0016; chip = ss(.35, .8, noise(26, octaves=3, seed=323)) * .010
    for back in (1, 0):                          # a tile shows below its own row line by a little; look one row up as well
        row = (np.floor(y * rows).astype(int) - back) % rows; v = ((y * rows) % 1 + back) * e; off = .5 * (row % 2); col = np.floor(x * per_row - off).astype(int); u = (x * per_row - off - col - .5) * w; k = row * per_row + col % per_row
        vv = v - per(k, jy) + u * per(k, ja); uu = u - (v - e / 2) * per(k, ja); half = w / 2 * per(k, jw); length = e * 1.0
        ins = np.minimum(half - np.abs(uu) + edge, length + .012 - vv + edge - .003 * (uu / half) ** 2) - chip * ss(.5, 1, vv / e); on = ins > 0; ed = np.clip(ins / .006, 0, 1)
        z = .010 + .070 * vv / e * .30 + uu * per(k, jt) + per(k, jz) - .0030 * (uu / half) ** 2 - (1 - np.sqrt(np.clip(1 - (1 - ed) ** 2, 0, 1))) * .005; z = np.where(on, z, -.004)
        up = z > H; H = np.where(up, z, H); I = np.where(up, k, I); V = np.where(up, vv, V); U = np.where(up, uu, U)
    gap = H < 0; grit = noise(110, octaves=3, seed=324); H = H + grit * .0005 + noise(30, octaves=3, seed=325) * .0011 + white(326, .9) * .00012
    q = per(I, r.random(n)); c = ramp(q, [(0, "#83695b"), (.3, "#957866"), (.6, "#a08370"), (.85, "#ab917c"), (1, "#8f7d70")]) * per(I, r.uniform(.86, 1.05, n))[..., None]; c *= (1 + .16 * noise(34, octaves=5, seed=327, gain=.6) + .06 * grit + .03 * white(328, .8))[..., None]
    c = mix(c, hexc("#5d5049"), (1 - ss(.0, .035, V)) * .60); c = mix(c, hexc("#62584e"), ss(-.15, .65, noise(4, octaves=5, seed=329, gain=.6)) * .55); li = ss(.32, .44, noise(40, octaves=5, seed=330, gain=.65) + .25 * noise(4, seed=331)); c = mix(c, hexc("#b9b7a2"), li * .62); li = ss(.40, .5, noise(54, octaves=4, seed=332, gain=.6) + .25 * noise(5, seed=333)); c = mix(c, hexc("#b39a45"), li * .45)
    moss = ss(.05, .5, noise(5, octaves=4, seed=334)) * (1 - ss(.0, .022, V)); c = mix(c, hexc("#535a2e"), moss * .7); H += moss * .003; c = mix(c, hexc("#1d1814"), gap * .85)
    save(7, "roof", c, H, np.clip(.86 + .06 * grit - .05 * li, 0, 1), metres, bump=1.0, reach=.035, shade=.55)


def clay():
    metres = 1.0; H = noise(4, octaves=3, seed=340) * .0022 + noise(18, octaves=4, seed=341, gain=.55) * .0011; wipe = brush(np.pi / 2 + noise(4, seed=342) * .12, 120, 343, 1.4); H += wipe * .00016; pit = ss(2.0, 3.2, white(344, 2.4)); H -= pit * .0012; H += white(345, 1.0) * .00016; spall = ss(.36, .42, noise(7, octaves=5, seed=346, gain=.6)); H -= spall * .0014
    c = ramp(.5 + .5 * noise(4, octaves=6, seed=347, gain=.62), [(0, "#5d4136"), (.35, "#775243"), (.65, "#8b6451"), (1, "#a07c65")]); c = mix(c, hexc("#5c4438"), ss(.0, .7, noise(7, octaves=5, seed=348, gain=.62)) * .55); c = mix(c, hexc("#a07b64"), spall * .45); c *= (1 + .04 * wipe + .05 * white(349, .8))[..., None]
    li = noise(11, octaves=6, seed=350, gain=.66) + .3 * noise(3, seed=351); c = mix(c, hexc("#9c9a86"), ss(.33, .44, li) * .55); c = mix(c, hexc("#b9b7a5"), ss(.48, .58, li) * .4); H += ss(.26, .4, li) * .0007; l2 = noise(17, octaves=5, seed=352, gain=.66) + .25 * noise(4, seed=353); c = mix(c, hexc("#a88a34"), ss(.42, .52, l2) * .45)
    c = mix(c, hexc("#3a2c24"), pit * .55); soot = ss(.1, .8, noise(3, octaves=5, seed=354)); c = mix(c, hexc("#453a33"), soot * .35); save(32, "clay", c, H, np.clip(.86 + .08 * ss(.26, .4, li) - .04 * wipe, 0, 1), metres, bump=1.5, reach=.02, shade=.4)


def slate():
    metres = 1.0; step = noise(3, 5, octaves=5, seed=360, gain=.55); lay = np.floor(step * 7) + ss(.80, 1.0, (step * 7) % 1); H = lay * .00055 + noise(9, 14, octaves=4, seed=361) * .0011 + noise(80, octaves=3, seed=362) * .00022; split = brush(np.pi / 2 + noise(3, seed=363) * .2, 90, 364, 1.0); H += split * .00010
    c = ramp(.5 + .5 * noise(3, 5, octaves=6, seed=365, gain=.6), [(0, "#484848"), (.4, "#5d5d5c"), (.7, "#716f6c"), (1, "#87837c")]); c = mix(c, hexc("#6d5c4c"), ss(.2, .7, noise(5, 8, octaves=5, seed=366, gain=.6)) * .45); c = mix(c, hexc("#5a5262"), ss(.2, .7, noise(4, octaves=4, seed=367)) * .30); c *= (1 + .05 * split + .04 * white(368, .8))[..., None]; edge = np.abs(np.roll(lay, 1, 0) - lay) > .15; c = mix(c, hexc("#9a9c9a"), blur(edge.astype(np.float32), 1.0) * .22)
    li = noise(12, octaves=6, seed=369, gain=.66) + .3 * noise(3, seed=370); c = mix(c, hexc("#a5a898"), ss(.36, .48, li) * .5); c = mix(c, hexc("#a08c3c"), ss(.42, .5, noise(19, octaves=5, seed=371, gain=.66) + .2 * noise(4, seed=372)) * .5); save(33, "slate", c, H, np.clip(.62 + .22 * ss(.3, .45, li) + .08 * noise(20, octaves=3, seed=373), 0, 1), metres, bump=1.5, reach=.015, shade=.4)
