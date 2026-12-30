"""Every outfit as a recipe over garments_parts.py."""
from garments_parts import *

OUTFITS = {}
def recipe(f): OUTFITS[f.__name__.strip("_")] = f; return f


@recipe
def lloyd(b):
    b.lining = "#59402c"
    linen = b.stuff("shirt", "#b9ae96", "linen", "#8f8468", sheen=.25, stitch=1, vary=.35, wear=.5); wool = b.stuff("coat", "#74523a", "twill", "#4a2f1b", stitch=1, sheen=.55, wear=.8); vst = b.stuff("waistcoat", "#46523f", "twill", "#2b3526", scale=.8, stitch=1, sheen=.45, wear=.6); face = b.stuff("facing", "#553520", "twill", "#33200f", scale=.8, stitch=1, sheen=.6)
    buff = b.stuff("breeches", "#7f6f53", "twill", "#5b4d36", scale=.8, depth=.9, stitch=1, sheen=.35, wear=.45, vary=.2); hide = b.stuff("leather", "#5b3a22", "leather", "#b08a58", stitch=1, sheen=.05, wear=1., rough=.55, vary=.9); dark = b.stuff("sole", "#33231a", "leather", scale=1.3, sheen=0, wear=.9, rough=.7); brass = b.stuff("metal", "#c09a55", "steel", metal=.55, sheen=0, rough=.40, scale=.6, depth=.5, wear=.5)
    breeches(b, buff, tri=850); boots(b, hide, dark, 1.13, fold=.065, tri=1300)
    d = shirt(b, linen, metal=brass, tri=800, unseen=under(1.46), v=(1.36, .35, 1.2), wide=.004, body=.009, full=.034, puff=(1.0, 1.5))
    vest(b, vst, brass, vy=1.27, hem=.965, tri=650); collar(b, d, linen, k=30, stand=.030, fall=.060, point=.022, th=.0018, open_=.5, spread=.012); bl = belt(b, b.J[INDEX["hips"]][1] + .075, hide, brass, tilt=-.012); pouch(b, bl, -.66, hide, brass, w=.092, h=.105)
    coat(b, wool, face, brass, lapel=dict(shape=((0, .062), (.10, .070), (.32, .034), (.50, .014))), tri=3000)


@recipe
def lloyd_shirt(b):
    b.lining = "#8a8069"
    linen = b.stuff("shirt", "#b9ae96", "linen", "#8f8468", sheen=.25, stitch=1, vary=.35, wear=.5); buff = b.stuff("breeches", "#8d7a58", "homespun", "#6b5a3c", scale=.7, depth=.8, stitch=1, sheen=.35, wear=.6); hose = b.stuff("stockings", "#b5a98e", "knit", scale=.6, depth=.6, sheen=.3); bone = b.stuff("metal", "#cbbd9c", "leather", sheen=0, rough=.4, scale=2.)
    b.cloth(legs(1.05, 1.24), buff, lambda s: .006 + .008 * smooth(1.0, .84, s.C[:, 1]) * smooth(1.2, .9, s.field("leg")), grow=1.045, pin=lambda s: (s.C[:, 1] > 1.03) | (s.field("leg") > 1.2), bend=1.4, tri=1900)
    d = shirt(b, linen, metal=bone, tri=3000, v=(1.31, .26, 1.1), wide=.004, hem=.925, tucked=False, body=.022, full=.040, grow=1.02); collar(b, d, linen, stand=.026, fall=.058, point=.016, th=.0018, open_=.7, spread=.012); lacing(b, d.surf, b.J[INDEX["spine"]][1] + .24 * b.k, b.J[INDEX["neck"]][1] - .165 * b.k, .035 * b.k, bone, n=4) if False else None



@recipe
def javier(b):
    b.lining = "#5f6a80"
    navy = b.stuff("coat", "#323a4f", "twill", "#4b5365", scale=.75, stitch=1, sheen=.55, wear=.25, vary=.35); steel = b.stuff("metal", "#8b9099", "steel", metal=.8, sheen=0, rough=.46, scale=.8, depth=.5, wear=.25); linen = b.stuff("shirt", "#cfccc2", "linen", "#a9a69b", sheen=.2, wear=.1, vary=.2); black = b.stuff("boots", "#2b2727", "leather", "#4a4545", stitch=1, sheen=.05, rough=.34, wear=.3, vary=.6)
    hide = b.stuff("leather", "#3d2f28", "leather", "#7b6a56", stitch=1, sheen=.05, rough=.45, wear=.4); dark = b.stuff("breeches", "#35363c", "twill", "#222328", scale=.8, stitch=1, sheen=.35, wear=.3); glove = b.stuff("gloves", "#988f7e", "leather", "#6d6555", scale=.6, stitch=1, sheen=.1, rough=.6, wear=.4); trim = b.stuff("trim", "#aab0bb", "linen", "#e0e4ea", scale=.5, sheen=.6, rough=.5, wear=.1)
    H, Nk = b.J[INDEX["hips"]], b.J[INDEX["neck"]]; k = b.k
    breeches(b, dark, end=1.2, tri=700, ease=.005, full=.004); boots(b, black, black, 1.07, slouch=.45, tri=1300, ease=.006, shaft=.004, heel=.026, creases=.7)
    d = coat(b, navy, None, steel, length=.60, sleeve=1.90, open_=None, ease=.012, sleeve_ease=.012, cuffs=0, collar_=None, lapel=None, bend=3.5, waist=1.045, tri=3000, flaps=False, buttons_=False, flare=lambda a: .30 + .10 * smooth(1., 2.6, a), slim=.6, vents=[(0., .02), (np.pi - .01, .12)], goal=.05, creases=.9, gores=(-2.3, -1.1, 1.1, 2.3))
    G = placket(b, d, navy, Nk[1] - .075 * k, H[1] + .115 * k, trim=trim, width=.03, k=12); y = np.linspace(Nk[1] - .115 * k, H[1] + .165 * k, 6)
    for i, yy in enumerate(y):                                                                  # braided frogs across the chest
        w = .085 * k * (1 - .06 * i)
        for sg in (1, -1): q = front_line(b, d.surf, yy, yy + .001, 0, 2)[0]; pts = np.array([[sg * w * t + (-.002 if sg < 0 else 0), yy - .010 * np.sin(np.pi * t), q[2] + .02] for t in np.linspace(.0, 1, 7)]); P, n = piping(b, d.surf, pts, trim, r=.0026, k=7, lift=np.where(np.arange(7) < 3, .0075, .0035) if sg < 0 else .0035, seg=4); buttons(b, d.surf, [P[-1]], steel, r=.0075, h=.005, lift=.002)
    stand_collar(b, d, navy, h=.044 * k, inner=linen, trim=trim, inh=.006); gloves(b, glove, cuff_=None, tri=1100)
    for q in "LR": g = gauntlet(b, q, navy, width=.085, flare=.10, lift=.006, surf=b.surf()); wq = np.zeros(len(b.J)); wq[INDEX[f"forearm_{q}"]] = 1; b.tube(g[-1], .0026, trim, wq, seg=5, closed=True); gauntlet(b, q, glove, width=.020, flare=.0, lift=.0035, surf=b.body)
    bl = belt(b, H[1] + .085 * k, hide, steel, tilt=-.006, tail=False, buckle="plate", width=.038); sb = belt(b, H[1] + .035 * k, hide, steel, width=.028, tail=False, pad=.008, drop=lambda a: -.055 * np.sin(a) * k + .0 * a, at=-.5, loops_=False)
    a = np.arctan2(sb[1][:, 0], sb[1][:, 2]); i = int(np.argmin(np.abs(a - 1.45))); p, n, w = sb[0][i], sb[1][i], sb[2][i]; s = np.cross(Y_, n); u = np.linspace(-1, 1, 5); v = np.linspace(0, 1, 6); U, V = np.meshgrid(u, v); F = p + s * (U * .030 * (1 - .25 * V) - .02 * V)[..., None] - Y_ * (V * .13 - .012)[..., None] + n * (.006 + .014 * (1 - U ** 2) * smooth(0, .3, V))[..., None]; b.slab(F, hide, w, N_=np.tile(n, (6, 5, 1)), th=.004); b.dome(F[1, 1], n, steel, w, r=.006); b.dome(F[1, 3], n, steel, w, r=.006); b.frog = F[-1, 2]
    b.palette.setdefault("shader", {})["fold_depth"] = 1.35


def skirted(b): b.hide_bones = ["thigh_L", "thigh_R", "hips"]


JAZ = lambda b: (b.J[INDEX["hips"]], b.J[INDEX["neck"]], b.k)


@recipe
def suho(b):
    b.lining = "#4b4f55"
    hood_ = b.stuff("hoodie", "#666a70", "knit", "#4c5055", scale=.42, depth=.55, stitch=1, sheen=.5, wear=.3, vary=.3); rib = b.stuff("rib", "#4d535d", "knit", "#3c4149", scale=.9, depth=1.1, sheen=.4, wear=.3); tee = b.stuff("tee", "#b9b8b3", "knit", "#a3a29c", scale=.30, depth=.35, stitch=1, sheen=.25, wear=.2, vary=.2); denim = b.stuff("jeans", "#3a4a66", "twill", "#9b7440", scale=.55, depth=.9, stitch=2, sheen=.2, wear=1., vary=.8)
    shoe = b.stuff("shoes", "#6f7276", "leather", "#c9c6bd", stitch=1, sheen=.1, rough=.6, wear=.5); white = b.stuff("sole", "#b5b2a8", "leather", scale=1.5, sheen=0, rough=.75, wear=.9); steel = b.stuff("metal", "#a7a9ad", "steel", metal=.6, sheen=0, rough=.4, scale=.5, depth=.4, wear=.2); H, Nk, k = JAZ(b)
    shoes(b, shoe, white, 1.87, heel=.012, laces=white, tri=1000, width=1.6); trousers(b, denim, 1.93, tri=2000, ease=.006, full=.010, knee=.014, hemw=.016, grow=1.05, bend=1.6)
    s = top(.93, 0, inset=-.01, wide=.012, drop=.012); t = b.cloth(s, tee, .012, grow=1.03, pin=lambda s: (neckline(s, .012, .012) < .013).astype(float), tri=900, bend=1.); stand_collar(b, t, tee, h=.014, lean=.3, th=.002)
    d = coat(b, hood_, None, None, length=0, waist=.93, sleeve=1.88, open_=lambda y: lerp(y, (1.45, .046), (1.35, .036), (1.1, .046), (.93, .054)), ease=.026, sleeve_ease=.018, cuffs=0, collar_=None, bend=1.8, tri=3300, vent=False, flaps=False, grow=1.02, goal=.06, creases=1.1); bag_hood(b, d, hood_, 1.05, low=1.31)
    for q in "LR": cuff(b, d, q, rib, width=.055, flare=-.02, lift=.003, turn=False, k=20, rows=4, clear=False)
    for sd, (P, D, W) in front_edges(b, d).items(): b.tube(d.surf.snap(P[::3] + D[::3] * .004, .002)[0], .0028, steel, W[::3], seg=4); sg = 1 if sd == "L" else -1; i = int(np.argmin(np.abs(P[:, 1] - H[1] - .13 * k))); b.patch(d.surf, P[i] + D[i] * .075 * k, Y_, (.115 * k, .145 * k, lambda U, V, x, y: (x + .018 * (1 - V) * (-sg) * smooth(-1, 1, U * -sg) * 1.6, y)), hood_, lift=.003, th=.003, n=(6, 6), bulge=.006)


@recipe
def baron(b):
    b.lining = "#5a2f2a"
    gown = b.stuff("gown", "#5a2b2c", "damask", "#46201f", scale=1.2, depth=.45, stitch=0, sheen=.6, wear=.25, rough=.75); fur = b.stuff("fur", "#6b5138", "fur", scale=.9, depth=1.3, sheen=.9, wear=.2, vary=.8); doub = b.stuff("doublet", "#3f4a3a", "twill", "#a38a4e", scale=.8, stitch=1, sheen=.5, wear=.3); linen = b.stuff("shirt", "#c9c1ae", "linen", "#a89f8a", sheen=.2, wear=.2)
    hose = b.stuff("hose", "#4a4038", "knit", scale=.5, depth=.6, sheen=.4, wear=.3); hide = b.stuff("leather", "#33251c", "leather", "#7a5d3e", stitch=1, sheen=.05, rough=.45, wear=.5); gold = b.stuff("metal", "#c39a4a", "steel", metal=.6, sheen=0, rough=.36, scale=.6, depth=.5, wear=.3); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.86, heel=.020, metal=gold, buckle=True, tri=800); trousers(b, hose, 1.95, tri=1300, ease=.004, full=.004, knee=.002, hemw=0, bend=1.5)
    d = robe(b, doub, length=.20, waist=1.05, sleeve=1.90, ease=.008, sleeve_ease=.012, flare=.35, tri=1700, bend=2.5, creases=1.); placket(b, d, doub, H[1] - .02, Nk[1] - .10 * k, gold, 10, k=14); stand_collar(b, d, doub, h=.032 * k, inner=linen, lean=.05)
    belt(b, H[1] + .10 * k, hide, gold, width=.036, buckle="plate", tail=False)
    d = coat(b, gown, fur, None, length=.80, sleeve=1.60, open_=lambda y: lerp(y, (1.46, .055), (1.35, .085), (1.1, .105), (.97, .105)), ease=.024, sleeve_ease=.045, cuffs=.0, collar_=None, lapel=None, bend=2.2, waist=1.05, tri=3000, flaps=False, vent=False, creases=.8, flare=lambda a: .12 + .30 * smooth(.4, 1.6, a), shin=.45, gores=(-2.0, 2.0)); furcollar(b, d, fur, 1.0)
    for q in "LR": cuff(b, d, q, fur, width=.075, flare=.02, lift=.013, th=.010, k=22, rows=4)
    a = np.linspace(-1, 1, 15); chain(b, [[.115 * k * x, Nk[1] - .055 * k - .24 * k * np.sqrt(1 - x * x * .97), .2] for x in a], gold)


def furcollar(b, d, reg, size=1., low=1.02, k=54, th=.012):
    """A thick shawl collar of fur running down both fronts."""
    P, out, W = neck_path(b, d, low, k); n = d.surf.snap(P)[1]; e = np.abs(np.linspace(-1, 1, k)); t = unit(np.gradient(P, axis=0)); D = np.cross(n, t); D *= np.sign((D * out).sum()); D = unit(fair(D, 4)); w = (.055 + .045 * smooth(.95, .3, e) + .012 * np.sin(e * 3)) * size; bk = smooth(.40, .15, e); G = []
    for i, x in enumerate(np.linspace(0, 1, 7)): q = P + D * (w * x)[:, None]; L = .004 + .024 * size * np.sin(np.pi * np.clip(x * .92 + .08, 0, 1)) ** .6; Q = d.surf.snap(q, L)[0]; Q = Q * (1 - bk[:, None] * (x < .5) * .0) + Y_ * (bk * .030 * np.cos(x * np.pi / 2))[:, None]; G.append(Q)
    G = np.array(G); G[1:-1] = .5 * G[1:-1] + .25 * (G[:-2] + G[2:]); b.slab(G, reg, W, N_=np.tile(n, (7, 1, 1)), th=th, wear=.2)


@recipe
def baroness(b):
    b.lining = "#a59a84"; skirted(b)
    silk = b.stuff("gown", "#3f5a58", "damask", "#33494a", scale=1.0, depth=.45, sheen=.7, wear=.2, rough=.62); under = b.stuff("petticoat", "#b3a68c", "linen", "#8d8067", scale=.8, stitch=1, sheen=.3, wear=.4); lace = b.stuff("lace", "#cbc3b1", "linen", "#b0a791", scale=1.6, depth=1.3, sheen=.3, wear=.1); wool = b.stuff("shawl", "#35202a", "damask", "#452a36", scale=.8, depth=.35, sheen=1., wear=.1); gold = b.stuff("metal", "#c39a4a", "steel", metal=.6, sheen=0, rough=.36, scale=.6, depth=.5); hide = b.stuff("leather", "#33251c", "leather", "#7a5d3e", stitch=1, sheen=.05, rough=.45); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.9, heel=.022, tri=500); gown_skirt(b, silk, y=1.045, length=.98, flare=.42, fullness=1.6, tri=3600, bend=1.6)
    d = bodice(b, silk, hem=1.045, sleeve=1.35, neck=(.045, .045), tri=1700, points=.045, sleeve_ease=.012, bend=5.)
    q = front_line(b, b.surf(), H[1] + .09 * k, Nk[1] - .150 * k, 0, 9); Q, qn, qw = b.surf().snap(q, .001); [b.dome(Q[i], qn[i], gold, qw[i], r=.0062, h=.0042, seg=8) for i in range(9)]      # gold buttons down the front
    P, out, W = neck_path(b, d, 1.28, 40); b.flange(P, out, np.broadcast_to(Y_, P.shape), np.array([np.stack([np.full(40, x), y + z * np.sin(np.arange(40) * 1.9)], 1) for x, y, z in ((-.003, -.006, 0), (-.002, .012, .0), (.002, .022, .0035))]), lace, W, closed=False, th=.001, clear=(b.body, slice(0, None)), gap=.002)
    for q in "LR":
        hd, el = b.J[INDEX[f"hand_{q}"]], b.J[INDEX[f"forearm_{q}"]]; lp, _ = d.loop(near=el * .7 + hd * .3); p, w = resample(d.Y[lp], 30, True, d.W[lp]); w /= w.sum(1, keepdims=True); c = p.mean(0); ax = unit(hd - el); o = p - c; o -= np.outer(o @ ax, ax); o = unit(o); a = np.arange(30) * 2 * np.pi / 30
        for L, r in ((.085, .034), (.050, .026)): pr = np.array([np.stack([.001 + r * max(t, 0.) ** 1.2 + .006 * t * np.sin(a * 9 + L * 99), np.full(30, L * t) + .010 * t * np.cos(a)], 1) for t in (-.06, .15, .5, 1.)]); b.flange(p, o, np.broadcast_to(ax, p.shape), pr, lace, w, closed=True, th=.001)
    G2 = shawl(b, wool, radius=(.078, .215), gap_=.50, tri=1500, front=.14, back=.12, drop=.02, hang=.06)
    a = np.linspace(-1, 1, 15); chain(b, [[.058 * k * x, Nk[1] - .040 * k - .075 * k * np.sqrt(1 - x * x * .97), .2] for x in a], gold, r=.0022, k=40, lift=.002, seg=4)


@recipe
def knight(b):
    b.hide_bones = ["hips", "spine", "chest"] + [f"{q}_{x}" for q in ("shoulder", "upper_arm", "forearm") for x in "LR"]                       # quilted from neck to wrist: no skin to poke through
    b.lining = "#5c4e36"
    quilt = b.stuff("gambeson", "#7a6a4c", "linen", "#5c4e36", scale=1.3, stitch=1, sheen=.3, wear=.8); steel = b.stuff("metal", "#a7abb2", "steel", metal=.6, sheen=0, rough=.36, scale=1.1, depth=.8, wear=.5); tab = b.stuff("tabard", "#3d4c5a", "twill", "#b79c5c", scale=.9, stitch=1, sheen=.45, wear=.6); hide = b.stuff("leather", "#4b3322", "leather", "#8f6c45", stitch=1, sheen=.05, wear=.8); dark = b.stuff("breeches", "#4a4034", "homespun", scale=.8, stitch=1, sheen=.3, wear=.8); mail_ = b.stuff("mail", "#8f939a", "mail", metal=.5, sheen=0, rough=.42, scale=.8, depth=.9, wear=.2); brass = b.stuff("brass", "#a8854a", "steel", metal=.55, sheen=0, rough=.42, scale=.6, depth=.5); H, Nk, k = JAZ(b)
    trousers(b, dark, 1.35, tri=500); boots(b, hide, hide, 1.10, tri=1100, slouch=.8, straps=(1.35, 1.62), metal=brass)
    d = robe(b, quilt, follow=.95, length=.34, waist=1.05, sleeve=1.80, ease=.016, sleeve_ease=.004, flare=.24, tri=1700, bend=6., quilt=("channels", .036, .0035), creases=.5, grow=1.0); stand_collar(b, d, quilt, h=.046 * k, th=.006)
    c = cuirass(b, steel, hide, brass, y0=1.022, tri=1000, ease=.030, arm=.040, neck=(.012, .016)); y = H[1] + .085 * k
    for at, w, L in ((0., .17, .56), (np.pi, .30, .56)): panel_down(b, tab, y - .02 * k, follow=.95, width=w * k, length=L * k, at=at, spread=.05, tri=420, gather=.25, cols=13)
    fauld(b, y + .012 * k, steel, None); tassets(b, y - .135 * k, steel, hide, brass)
    bl = belt(b, y + .010 * k, hide, brass, width=.050, pad=.018); pouch(b, bl, -1.9, hide, brass, w=.080, h=.090)
    for q in "LR": pauldron(b, q, steel, trim=brass, rivets=False); gauntlet(b, q, steel, width=.115, flare=.15, lift=.011)
    gloves(b, hide, tri=700)


def kettle(b, reg, trim=None, brim=.045, height=1.0, leather=None):
    c, rx, ry, rz = head_box(b); e = .013; X, Z = rx + e, rz + e; top_ = ry + .016; y0 = -.020; prof = [(1 + brim / X, y0 - .020), (1 + brim * .98 / X, y0 - .017), (1 + brim * .5 / X, y0 - .004), (1.02, y0 + .008), (1.0, y0 + .022)] + [(np.cos(a), y0 + .022 + (top_ - y0 - .022) * np.sin(a) * height) for a in np.radians([18, 36, 54, 70, 82])]; G, a = lathe(b, prof, reg, c, X, Z, tilt=-3, k=28, th=.003); w = np.zeros(len(b.J)); w[INDEX["head"]] = 1; b.tube(G[0], .0036, reg if trim is None else trim, w, seg=5, closed=True, wear=.8)
    q = G[4:, :][:, 0], G[4:, :][:, 14]; ridge = np.concatenate([G[5:, 0], G[5:, 14][::-1]]); b.tube(ridge, .0032, reg if trim is None else trim, w, seg=5, wear=.7)
    for i in range(0, 28, 4): p = G[3, i] * .5 + G[4, i] * .5; b.dome(p, unit((p - c) * [1, 0, 1]), reg if trim is None else trim, w, r=.0055, h=.004, seg=6)
    if leather is not None: chin(b, leather, c, X, y0)
    return G


def chin(b, reg, c, X, y0, width=.014):
    """A strap from ear to ear under the jaw."""
    v = b.skull.P[np.unique(b.skull.T)]; jaw = v[(np.abs(v[:, 0]) < .03)]; low = jaw[jaw[:, 1] < c[1] - .06]; cy = c[1] - .050; zc = c[2] + .012; t = np.linspace(-1, 1, 29); an = t * np.radians(178); d = np.stack([np.sin(an), -np.cos(an), 0 * an + .16 * np.cos(an)], 1); h, _ = b.skull.ray(np.tile([0, cy, zc], (29, 1)), d, far=.13, first=False); h = np.where(h > 0, h, .07); h = np.maximum(h, fair(h[:, None], 5)[:, 0]); P = np.array([0, cy, zc]) + unit(d) * (h + .004)[:, None]; m = P[:, 1] < c[1] + y0 + .014; P = fair(resample(P[m], 21, False)[0], 3); q_, n_, _ = b.body.snap(P); sd = ((P - q_) * n_).sum(1); P = P + n_ * np.maximum(.0035 - sd, 0)[:, None]; P = fair(P, 1); W = np.zeros((21, len(b.J))); W[:, INDEX["head"]] = 1; tn = unit(np.gradient(P, axis=0)); n = unit(P - [0, cy, zc]); s = unit(np.cross(n, tn)); b.slab(np.stack([P + s * width / 2, P - s * width / 2]), reg, W, N_=np.tile(n, (2, 1, 1)), th=.002)


@recipe
def guard(b):
    b.lining = "#54492f"
    quilt = b.stuff("gambeson", "#8a7a5c", "linen", "#66583f", scale=1.3, stitch=1, sheen=.3, wear=.9); steel = b.stuff("metal", "#9da1a7", "steel", metal=.6, sheen=0, rough=.40, scale=1., depth=1., wear=.6); tab = b.stuff("tabard", "#4c5a50", "homespun", "#b7a067", scale=.7, depth=.8, stitch=1, sheen=.45, wear=.8); hide = b.stuff("leather", "#4b3322", "leather", "#8f6c45", stitch=1, sheen=.05, wear=.8); dark = b.stuff("breeches", "#5a4b3a", "homespun", scale=.8, stitch=1, sheen=.3, wear=.8); H, Nk, k = JAZ(b)
    trousers(b, dark, 1.4, tri=450); boots(b, hide, hide, 1.32, tri=700, slouch=.9); d = robe(b, quilt, follow=.95, length=.36, waist=1.05, sleeve=1.88, ease=.018, sleeve_ease=.012, flare=.26, tri=2000, bend=6., quilt=("channels", .040, .004), creases=.5, grow=1.0); stand_collar(b, d, quilt, h=.050 * k, th=.007)
    s = top(1.02, 0, inset=.055, wide=.02, drop=.02); t = b.cloth(s, tab, .015, thick=.008, bond="all", grow=1.01, bend=1.5, pin=lambda s: (neckline(s, .02, .02) < .013).astype(float), skirt=dict(follow=.95, length=.44 * k, flare=.18, vent=[(np.pi / 2, .0), (-np.pi / 2, .0)], gores=(-1.57, 1.57)), tri=1300); bl = belt(b, H[1] + .09 * k, hide, steel, width=.045); kettle(b, steel, leather=hide); pouch(b, bl, -1.2, hide, steel, w=.08, h=.09)


@recipe
def labourer(b):
    b.lining = "#4a3524"
    linen = b.stuff("shirt", "#a59a80", "homespun", "#7f745c", scale=.55, depth=.7, stitch=1, sheen=.3, wear=1.); jerk = b.stuff("jerkin", "#6a4c33", "leather", "#a07c50", stitch=1, sheen=.1, wear=1., rough=.75, vary=1.); wool = b.stuff("trousers", "#5f5a4a", "homespun", "#46412f", scale=.8, stitch=1, sheen=.35, wear=1.); hide = b.stuff("leather", "#4b3524", "leather", "#8f6c45", stitch=1, sheen=.05, wear=1.); rag = b.stuff("wraps", "#8d8064", "homespun", scale=.7, sheen=.3, wear=1.); iron = b.stuff("metal", "#6f6a62", "steel", metal=.5, sheen=0, rough=.55); H, Nk, k = JAZ(b)
    trousers(b, wool, 1.55, tri=900, full=.018, knee=.022, hemw=.012); shoes(b, hide, hide, 1.86, heel=.004, tri=450, slouch=1.) if False else shoes(b, hide, hide, 1.86, heel=.004, tri=450)
    for q in "LR": wraps(b, rag, q, 1.40, 1.90, 6)
    d = shirt(b, linen, tri=1500, end=1.32, hem=.97, cuffs=False, v=(1.36, .30, 1.0), full=.034, body=.016, gath=.2, puff=(.1, .7)); [rolled(b, d, q, linen) for q in "LR"]
    v = coat(b, jerk, None, iron, length=.16, waist=1.04, sleeve=0, open_=lambda y: lerp(y, (1.45, .05), (1.30, .045), (1.1, .040), (1.0, .05)), ease=.012, cuffs=0, collar_=None, bend=5., tri=1300, vent=False, flaps=False, buttons_=False, wide=.01, flare=lambda a: 0 * a + .22, creases=1.2)
    belt(b, H[1] + .10 * k, hide, iron, width=.04)


@recipe
def tradesman(b):
    b.lining = "#4b3520"
    linen = b.stuff("shirt", "#a99f8a", "linen", "#847a64", scale=.8, stitch=1, sheen=.3, wear=.8); hide = b.stuff("apron", "#74512f", "leather", "#b08a55", stitch=1, sheen=.05, wear=1., rough=.62, vary=1.); wool = b.stuff("trousers", "#4b4d50", "twill", "#33353a", stitch=1, sheen=.35, wear=.9); boot = b.stuff("leather", "#3f2c20", "leather", "#80603e", stitch=1, sheen=.05, wear=1.); iron = b.stuff("metal", "#8f7a50", "steel", metal=.55, sheen=0, rough=.45); H, Nk, k = JAZ(b)
    trousers(b, wool, 1.62, tri=900, full=.014, knee=.016); boots(b, boot, boot, 1.45, tri=750, slouch=1.); d = shirt(b, linen, tri=1500, end=1.25, hem=.96, cuffs=False, v=(1.37, .28, 1.0), gath=.2); [rolled(b, d, q, linen) for q in "LR"]; collar(b, d, linen, stand=.022, fall=.045, point=.012, th=.0018, open_=.3, k=26)
    y = H[1] + .10 * k; ap = panel_down(b, hide, y, follow=.95, width=.50 * k, length=.66 * k, spread=.10, tri=600, gather=0., cols=20, bend=8., creases=1.5); G = bib(b, hide, y - .015, Nk[1] - .20 * k, w0=.34 * k, w1=.20 * k, th=.003); belt(b, y, boot, iron, width=.036, tail=False)
    for sg in (1, -1): a = G[0, 0 if sg < 0 else -1] + [0, -.012, .0]; strap(b, [a + [-sg * .008, 0, 0], [sg * .085 * k, Nk[1] - .10 * k, .12], [sg * .075 * k, Nk[1] - .035 * k, .02], [sg * .05 * k, Nk[1] - .09 * k, -.10], [-sg * .02 * k, Nk[1] - .22 * k, -.14], [-sg * .10 * k, y + .01, -.12]], hide, width=.022, k=22); b.dome(a + [-sg * .008, 0, .006], [0, 0, 1.], iron, b.surf().snap(a[None])[2][0], r=.008)
    c = ap.surf.P[np.argmin(np.linalg.norm(ap.surf.P - [0, y - .22 * k, .3], axis=1))]; b.patch(ap.surf, c + [0, .05, 0], Y_, (.20 * k, .13 * k, "round"), hide, lift=.003, th=.003, n=(5, 7), bulge=.004)


@recipe
def baker(b):
    """Otto: floury linen, sleeves rolled, a long apron tied twice round and a soft cap."""
    b.lining = "#8f8876"
    linen = b.stuff("shirt", "#b9b1a0", "linen", "#94896f", scale=.8, stitch=1, sheen=.3, wear=.5); apron_ = b.stuff("apron", "#cfc8b8", "linen", "#a39a84", scale=1.2, stitch=1, sheen=.25, wear=.9); wool = b.stuff("trousers", "#5d4a3a", "twill", "#40322a", stitch=1, sheen=.35, wear=.7); boot = b.stuff("leather", "#43301f", "leather", "#80603e", stitch=1, sheen=.05, wear=.9); red = b.stuff("scarf", "#8a3b2c", "linen", "#b98a6a", scale=.7, stitch=1, sheen=.3, wear=.4); cap = b.stuff("cap", "#c9c1b0", "linen", "#a0967f", scale=.9, stitch=1, sheen=.25, wear=.5); H, Nk, k = JAZ(b)
    trousers(b, wool, 1.62, tri=700, full=.016, knee=.016); boots(b, boot, boot, 1.40, tri=600, slouch=.8); d = shirt(b, linen, tri=1500, end=1.22, hem=.96, cuffs=False, v=(1.39, .26, 1.0), gath=.3); [rolled(b, d, q, linen) for q in "LR"]; stand_collar(b, d, red, h=.024 * k, low=1.32, th=.003)
    y = H[1] + .10 * k; panel_down(b, apron_, y, follow=.95, width=.56 * k, length=.72 * k, spread=.12, tri=800, gather=.5, cols=22, bend=2.5, creases=1.4); G = bib(b, apron_, y - .015, Nk[1] - .20 * k, w0=.36 * k, w1=.24 * k, th=.002); belt_band(b, apron_, y, .032)
    for sg in (1, -1): a = G[0, 0 if sg < 0 else -1] + [0, -.010, .0]; strap(b, [a + [-sg * .008, 0, 0], [sg * .085 * k, Nk[1] - .10 * k, .12], [sg * .075 * k, Nk[1] - .035 * k, .02], [sg * .05 * k, Nk[1] - .09 * k, -.10], [-sg * .02 * k, Nk[1] - .22 * k, -.14], [-sg * .10 * k, y + .01, -.12]], apron_, width=.026, k=22)
    beret(b, cap, cap, puff=.030, lean=.15)


@recipe
def merchant(b):
    b.hide_bones = [f"{q}_{x}" for q in ("shoulder", "upper_arm") for x in "LR"]
    b.lining = "#4a3640"
    coat_ = b.stuff("coat", "#574049", "twill", "#3a2a32", scale=.8, stitch=1, sheen=.65, wear=.3); face = b.stuff("facing", "#8d7448", "damask", "#75603a", scale=.7, depth=.5, sheen=.5, wear=.3); gold = b.stuff("sash", "#a5803f", "twill", "#7a5c2a", scale=.7, sheen=.7, wear=.3); linen = b.stuff("shirt", "#c4bca6", "linen", "#a0977f", sheen=.2, wear=.2); hose = b.stuff("hose", "#4d463e", "twill", stitch=1, sheen=.35, wear=.4); hide = b.stuff("leather", "#3a281e", "leather", "#7a5d3e", stitch=1, sheen=.05, rough=.5, wear=.6); brass = b.stuff("metal", "#b8934c", "steel", metal=.55, sheen=0, rough=.4, scale=.6, depth=.5); H, Nk, k = JAZ(b)
    trousers(b, hose, 1.5, tri=500); boots(b, hide, hide, 1.36, tri=650, slouch=.8); d = shirt(b, linen, tri=450, unseen=under(1.55), end=1.84, metal=None, v=(1.38, .25, 1.), body=.008, full=.028, puff=(1., 1.5)); stand_collar(b, d, linen, h=.028 * k, low=1.3, th=.002)
    vest(b, face, brass, vy=1.33, hem=.93, points=.0, tri=500, nb=6, pockets=False); sash(b, H[1] + .10 * k, gold, width=.11); coat(b, coat_, face, brass, length=.74, sleeve=1.70, open_=lambda y: lerp(y, (1.46, .055), (1.3, .085), (1.1, .10), (.97, .10)), ease=.022, sleeve_ease=.020, cuffs=.08, collar_=dict(stand=.03, fall=.055, low=1.415), lapel=dict(shape=((0, .055), (.10, .055), (.45, .030), (1.1, .022))), tri=2500, bend=2.4, flaps=False, buttons_=False, shin=.4, vent=False)
    beret(b, coat_, gold)


def beret(b, reg, band=None, puff=.045, lean=.35):
    """A soft velvet cap flopping to one side."""
    c, rx, ry, rz = head_box(b); e = .012; X, Z = rx + e, rz + e; y0 = .012; k = 32
    def wob(a, t, P): P = P.copy(); f = smooth(.18, .7, t); P[:, 0] += lean * .05 * f + .004 * f * np.sin(a * 7); P[:, 1] += -lean * .035 * np.sin(a) * f + .003 * np.sin(a * 9 + 1) * f * (t < .95); return P
    lathe(b, [(1.0, y0 - .004), (1.01, y0 + .012), (1.02 + puff / X * .8, y0 + .020), (1 + puff / X * 1.25, y0 + .038), (1 + puff / X, y0 + .060), (.92, y0 + .076), (.62, ry + .012), (.25, ry + .018)], reg, c, X, Z, tilt=-6, k=k, th=.003, wob=wob); lathe(b, [(1.015, y0 - .008), (1.03, y0 + .002), (1.03, y0 + .012), (1.015, y0 + .020)], reg if band is None else band, c, X, Z, tilt=-6, k=k, th=.002)


@recipe
def elder(b):
    b.lining = "#4a3d2f"; skirted(b)
    wool = b.stuff("tunic", "#57604f", "homespun", "#3f473a", scale=.75, stitch=1, sheen=.5, wear=.8); cowl = b.stuff("cowl", "#6d5a45", "twill", "#4f402f", scale=.9, stitch=1, sheen=.6, wear=.7); hide = b.stuff("leather", "#4a3626", "leather", "#86663f", stitch=1, sheen=.05, wear=.9); rope = b.stuff("rope", "#94835e", "homespun", scale=.4, depth=1.4, sheen=.3); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.86, heel=.004, tri=450); robe(b, wool, length=.88, waist=1.05, sleeve=1.90, ease=.016, sleeve_ease=.022, bell=.014, flare=.24, tri=3300, bend=1.6, shin=.5, fullness=1.12, gather=.3, belt_pin=True)
    P, out = girdle(b, H[1] + .10 * k, 0, 40, .008); W = hip_weights(b, P); a = np.arctan2(out[:, 0], out[:, 2]); b.tube(P + Y_ * (.006 * np.sin(a * 2))[:, None], .008, rope, W, seg=6, closed=True); i = int(np.argmin(np.abs(a - .25)))
    for dx, L in ((.0, .30), (.022, .24)): t = np.linspace(0, 1, 8); q = P[i] + out[i] * .012 + np.outer(t, [dx * 1.2, -L, 0]) + np.outer(np.sin(t * 3), [.006, 0, 0]); q = b.surf().snap(q, .010)[0]; b.tube(q, .0065, rope, b.hang_weights(q, np.tile(W[i], (8, 1)), np.ones(8)), seg=5); b.dome(q[-1], [0, -1., 0], rope, b.hang_weights(q[-1:], W[i][None], np.ones(1))[0], r=.013, h=.012)
    s = shawl(b, cowl, radius=(.055, .165), tri=1000, front=.10, back=.12, bend=1.2, hang=.10); bag_hood(b, s, cowl, .9, low=1.2)


@recipe
def maid(b):
    b.lining = "#6b655a"; skirted(b)
    dress = b.stuff("dress", "#4f5867", "twill", "#383f4d", scale=.8, stitch=1, sheen=.4, wear=.5); linen = b.stuff("chemise", "#bfb6a2", "linen", "#9a917a", sheen=.25, stitch=1, wear=.3); apron_ = b.stuff("apron", "#b8ae98", "linen", "#8f866e", scale=1.2, stitch=1, sheen=.25, wear=.9); cord = b.stuff("cord", "#6d3f36", "twill", scale=.4, sheen=.4); hide = b.stuff("leather", "#46301f", "leather", "#86663f", stitch=1, sheen=.05); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.88, heel=.010, tri=400); c = bodice(b, linen, hem=1.12, sleeve=1.12, neck=(.050, .050), tri=1300, ease=.005, bend=.8, puff=.030, gather=.9, goal=.2, points=0, sleeve_ease=.02); [rolled(b, c, q, linen, width=.030, bulk=.008) for q in "LR"]; P, out, W = neck_path(b, c, 1.28, 36); b.flange(P, out, np.broadcast_to(Y_, P.shape), np.array([np.stack([np.full(36, x), y + z * np.sin(np.arange(36) * 2.1)], 1) for x, y, z in ((-.002, -.006, 0), (0, .008, .001), (.004, .016, .003))]), linen, W, closed=False, th=.001, clear=(b.body, slice(0, None)), gap=.002)
    gown_skirt(b, dress, y=1.045, length=.90, flare=.29, fullness=1.4, tri=1700, bend=1.2); d = bodice(b, dress, hem=1.045, sleeve=0, neck=(.095, .075), tri=900, ease=.006, inset=.022, bend=6., points=.0, v=(1.12, .22, .3), goal=.3)
    lacing(b, b.surf(), H[1] + .15 * k, Nk[1] - .235 * k, .075 * k, cord, n=6); y = H[1] + .122 * k; panel_down(b, apron_, y, width=.44 * k, length=.68 * k, spread=.20, tri=900, gather=.9, grow=1.03); belt_band(b, apron_, y, .030)


def belt_band(b, reg, y, width=.03, k=36, bow=True):
    """An apron string, tied behind."""
    P, out = girdle(b, y, 0, k, .004); W = hip_weights(b, P); w = width / 2; b.flange(P, out, np.broadcast_to(Y_, P.shape), np.array([(-.001, w), (.0015, 0), (-.001, -w)]), reg, W, closed=True, th=.002)
    if bow:
        i = int(np.argmin(out[:, 2])); p, n, wt = P[i], out[i], W[i]; s = np.cross(Y_, n)
        for sg in (1, -1):
            t = np.linspace(0, 1, 7); q = p + n * .008 + np.outer(np.sin(t * np.pi) * .060, s * sg) + np.outer(-.020 * np.sin(t * np.pi * .9) + .012 * np.cos(t * np.pi), Y_) + np.outer(np.sin(t * np.pi) * .014, n); b.slab(np.stack([q + (Y_ * .7 + n * .4) * (.012 * z) for z in (1, -1)]), reg, wt, N_=np.tile(n, (2, 7, 1)), th=.0018); q = p + n * .008 + np.outer(t, s * sg * .035 - Y_ * .24); q = b.surf().snap(q, .006)[0]; b.slab(np.stack([q + s * (.012 * z) for z in (1, -1)]), reg, b.hang_weights(q, np.tile(wt, (7, 1)), np.ones(7)), N_=np.tile(n, (2, 7, 1)), th=.0018)


@recipe
def goodwife(b):
    b.lining = "#8a806a"; skirted(b)
    dress = b.stuff("kirtle", "#6e4638", "homespun", "#4f3027", scale=.7, stitch=1, sheen=.45, wear=.7); linen = b.stuff("chemise", "#b7ad97", "linen", "#8f866e", sheen=.25, stitch=1, wear=.4); shaw = b.stuff("shawl", "#5e6653", "homespun", "#454c3c", scale=1., depth=1.2, sheen=.7, wear=.5); scarf = b.stuff("scarf", "#a8997c", "linen", "#7f7258", stitch=1, sheen=.3, wear=.4); hide = b.stuff("leather", "#46301f", "leather", sheen=.05); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.88, heel=.006, tri=400); gown_skirt(b, dress, y=1.045, length=.90, flare=.27, fullness=1.35, tri=1700, bend=1.3); c = bodice(b, linen, hem=1.2, sleeve=1.86, neck=(.03, .03), tri=700, ease=.005, bend=.8, puff=.0, gather=.6, sleeve_ease=.030, points=0); d = bodice(b, dress, hem=1.045, sleeve=1.15, neck=(.06, .05), tri=900, sleeve_ease=.018, bend=2.5, points=0.); y = H[1] + .120 * k; panel_down(b, scarf, y, width=.40 * k, length=.60 * k, spread=.18, tri=500, gather=.8); belt_band(b, scarf, y, .034, bow=False); shawl(b, shaw, radius=(.060, .172), gap_=.24, tri=1000, front=.20, back=.18, hang=.06); hood(b, scarf, tri=500, ease=.014, chin=112, face=.05, neck_=.03)


@recipe
def worker_f(b):
    b.lining = "#5b5236"
    tunic = b.stuff("tunic", "#74663f", "homespun", "#54492b", scale=.7, stitch=1, sheen=.4, wear=.9); linen = b.stuff("shirt", "#b0a68f", "linen", "#8a8069", sheen=.25, stitch=1, wear=.7); wool = b.stuff("trousers", "#4c4a45", "twill", "#33322e", stitch=1, sheen=.35, wear=1.); hide = b.stuff("leather", "#553a26", "leather", "#96724a", stitch=1, sheen=.05, wear=1.); brass = b.stuff("metal", "#9a8250", "steel", metal=.55, sheen=0, rough=.45); H, Nk, k = JAZ(b)
    trousers(b, wool, 1.45, tri=700, full=.010); boots(b, hide, hide, 1.24, tri=850, fold=.045); d = shirt(b, linen, tri=1000, end=1.28, hem=1.05, cuffs=False, v=(1.36, .28, 1.), body=.008, full=.030, gath=.3); [rolled(b, d, q, linen) for q in "LR"]
    robe(b, tunic, length=.30, waist=1.05, sleeve=.42, ease=.010, sleeve_ease=.012, flare=.34, v=(1.33, .32, .8), wide=.012, tri=2000, bend=1.8, belt_pin=True, gather=.3); bl = belt(b, H[1] + .10 * k, hide, brass, width=.044); pouch(b, bl, -1.15, hide, brass, w=.085, h=.09)


@recipe
def child(b):
    b.lining = "#4a382c"
    linen = b.stuff("shirt", "#ada38c", "linen", "#867c64", scale=.8, stitch=1, sheen=.3, wear=.9); wool = b.stuff("trousers", "#5b5140", "homespun", "#413929", scale=.8, stitch=1, sheen=.35, wear=1.); vst = b.stuff("waistcoat", "#6b4a38", "twill", "#4a3124", scale=.8, stitch=1, sheen=.5, wear=.7); hide = b.stuff("leather", "#4a3323", "leather", "#86663f", stitch=1, sheen=.05, wear=1.); bone = b.stuff("metal", "#a89468", "leather", scale=2., sheen=0, rough=.5); H, Nk, k = JAZ(b)
    trousers(b, wool, 1.72, tri=1000, full=.016, knee=.022, hemw=.022); shoes(b, hide, hide, 1.86, heel=.004, tri=450); d = shirt(b, linen, tri=1500, end=1.40, hem=.96, cuffs=False, v=(1.38, .28, 1.), full=.034, body=.014); [rolled(b, d, q, linen, bulk=.010) for q in "LR"]; collar(b, d, linen, stand=.018, fall=.034, point=.006, th=.0018, open_=.3, k=24); vest(b, vst, bone, vy=1.25, hem=.985, tri=900, nb=4, points=.015, pockets=False, ease=.010); belt(b, H[1] + .07 * k, hide, bone, width=.026, tail=False)


@recipe
def lender(b):
    b.hide_bones = [f"{q}_{x}" for q in ("shoulder", "upper_arm") for x in "LR"]
    b.lining = "#3b2732"
    black = b.stuff("coat", "#2b2a2e", "twill", "#46444b", scale=.8, stitch=1, sheen=.5, wear=.3, vary=.4); linen = b.stuff("cravat", "#c8c4b8", "linen", "#a7a294", sheen=.25, wear=.1); vst = b.stuff("waistcoat", "#4b3340", "damask", "#3b2732", scale=.5, depth=.5, sheen=.5, wear=.2); hide = b.stuff("leather", "#4a2f20", "leather", "#96724a", stitch=1, sheen=.05, rough=.5, wear=.7); boot = b.stuff("boots", "#262224", "leather", "#454044", stitch=1, sheen=.05, rough=.36, wear=.4); silver = b.stuff("metal", "#a9adb4", "steel", metal=.6, sheen=0, rough=.34, scale=.6, depth=.5); felt = b.stuff("hat", "#252428", "fur", scale=.5, depth=.25, sheen=.8, rough=.8, wear=.2); H, Nk, k = JAZ(b)
    trousers(b, black, 1.3, tri=500, full=.004); boots(b, boot, boot, 1.16, tri=1000, slouch=.5, heel=.026); d = shirt(b, linen, tri=350, unseen=under(1.74), end=1.84, metal=silver, v=None, body=.006, full=.018, puff=(1., 1.5)); stand_collar(b, d, linen, h=.052 * k, th=.002, low=1.3); vest(b, vst, silver, vy=1.30, hem=.97, tri=600, nb=7); cravat(b, linen)
    coat(b, black, None, silver, length=.80, sleeve=1.86, open_=lambda y: lerp(y, (1.46, .052), (1.3, .055), (1.12, .035), (1.0, .07)), ease=.013, sleeve_ease=.010, cuffs=.06, cuff_flare=.05, collar_=dict(stand=.045, fall=.055, point=.012, low=1.415), lapel=dict(shape=((0, .070), (.08, .080), (.30, .028), (.40, .010))), tri=2800, bend=3., flaps=True, nb=5, shin=.4, slim=.6)
    st = [[.11 * k, H[1] + .02 * k, .12], [.06 * k, H[1] + .22 * k, .20], [-.04 * k, H[1] + .38 * k, .2], [-.105 * k, Nk[1] - .05 * k, .06], [-.10 * k, Nk[1] - .05 * k, -.04], [-.02 * k, H[1] + .30 * k, -.2], [.10 * k, H[1] + .08 * k, -.16], [.19 * k, H[1] - .01 * k, .0]]; P, n, w = strap(b, st, hide, width=.030, lift=.007, k=40, closed=True); ledger(b, hide, linen, silver); tophat(b, felt, hide)


def cravat(b, reg):
    """A folded neckcloth with two falling ends."""
    nk = b.J[INDEX["neck"]]; k = b.k; S = b.body; an = np.linspace(-np.pi, np.pi, 26, endpoint=False); d = np.stack([np.sin(an), 0 * an, np.cos(an)], 1); w = np.zeros(len(b.J)); w[INDEX["neck"]] = .7; w[INDEX["chest"]] = .3; G = []
    for v in np.linspace(1, -1, 7): c = np.array([0, nk[1] + (.012 + .022 * v) * k, nk[2] + .004]); o = np.tile(c, (26, 1)) + d * 0; o[:, 1] -= .022 * k * np.cos(an) * .8; h, _ = S.ray(o, d, far=.2, first=True); h = np.where(h > 0, h, np.median(h[h > 0])); G.append(o + d * (fair(h[:, None], 3, True)[:, 0] + .008 + .004 * np.cos(v * 7 + np.sin(an * 2)))[:, None])
    b.slab(np.array(G), reg, w, N_=np.tile(d, (7, 1, 1)), th=.003, closed=True); p = G[5][13] + [0, -.006, .008]; W = b.surf().snap(p[None])[2][0]; b.dome(p, [0, .1, 1.], reg, W, r=.019, h=.016, seg=10, rings=3)
    for sg, L in ((1, .19), (-1, .16)): c = 9; r = 11; u = np.linspace(-1, 1, c); t = np.linspace(0, 1, r); X = np.stack([np.stack([p[0] + sg * .010 + u * (.014 + .034 * tt), np.full(c, p[1] - .010 - L * tt * k), np.full(c, p[2] + .030) + .006 * np.cos(u * 7) * (1 - .4 * tt)], 1) for tt in t]); Q, n, _ = b.surf().snap(X.reshape(-1, 3), .006 + (.004 if sg > 0 else 0)); Q = Q.reshape(r, c, 3); Q[..., 2] += .006 * np.cos(u * 7)[None] + .004; b.slab(Q, reg, b.surf().snap(X.reshape(-1, 3))[2].reshape(r, c, -1), N_=np.tile([0, 0, 1.], (r, c, 1)), th=.0015)


def ledger(b, hide, paper, metal, at=(1.45,), y=-.10):
    """The account book riding on the hip."""
    H, k = b.J[INDEX["hips"]], b.k; an = 1.35; n = np.array([np.sin(an), 0, np.cos(an)]); h, _ = b.surf().ray(np.array([[0, H[1] - .06 * k, H[2]]]), n[None], far=.6, first=False); p = np.array([0, H[1] - .06 * k, H[2]]) + n * (h[0] + .004); s = np.cross(Y_, n); w = np.zeros(len(b.J)); w[INDEX["hips"]] = .6; w[INDEX["thigh_L"]] = .4; a, c, t = .085, .115, .032
    def box(x0, x1, y0, y1, z0, z1, reg, cr=.004):
        q = np.array([[x, yy, z] for x in (x0, x1) for yy in (y0, y1) for z in (z0, z1)]); X = p + s * q[:, :1] + Y_ * q[:, 1:2] + n * q[:, 2:]; f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; b.solid(X, [t_ for g in f for t_ in ([g[0], g[1], g[2]], [g[0], g[2], g[3]])], reg, w, crease=30)
    box(-a, a, -c, c, 0, .0045, hide); box(-a, a, -c, c, t, t + .0045, hide); box(-a, -a + .005, -c, c, .0, t + .004, hide); box(-a + .004, a - .005, -c + .005, c - .005, .004, t, paper); box(a - .055, a - .035, -c - .002, c + .002, t + .003, t + .0065, hide); b.dome(p + s * (a - .045) + n * (t + .0065), n, metal, w, r=.008)


def tophat(b, reg, band):
    c, rx, ry, rz = head_box(b); X, Z = rx + .012, rz + .012; y0 = .022
    def wob(a, t, P): P = P.copy(); P[:, 1] += .014 * np.cos(a * 2 + np.pi) * smooth(.22, .0, t) * -1; return P
    lathe(b, [(1.50, y0 + .004), (1.49, y0 + .008), (1.25, y0 + .001), (1.03, y0 + .002), (1.0, y0 + .012), (.955, y0 + .055), (.95, y0 + .105), (1.0, y0 + .165), (1.035, y0 + .190), (1.02, y0 + .197), (.80, y0 + .194), (.25, y0 + .192)], reg, c, X, Z, tilt=-5, k=30, th=.004, wob=wob); lathe(b, [(1.012, y0 + .006), (1.008, y0 + .018), (.985, y0 + .034), (.975, y0 + .040)], band, c, X, Z, tilt=-5, k=30, th=.002)


@recipe
def lacona(b):
    b.hide_bones = [f"{q}_{x}" for q in ("shoulder", "upper_arm") for x in "LR"]
    b.lining = "#54303a"
    broc = b.stuff("coat", "#6a3340", "damask", "#532833", scale=1.1, depth=.5, sheen=.65, wear=.12, rough=.62); gold = b.stuff("trim", "#b08a48", "twill", "#d0ac66", scale=.5, sheen=.7, rough=.55, wear=.2); sat = b.stuff("waistcoat", "#a89468", "damask", "#8c7a52", scale=.6, depth=.4, sheen=.6, wear=.1, rough=.5); linen = b.stuff("lace", "#cfc8b6", "linen", "#b3ab96", scale=1.5, depth=1.2, sheen=.3, wear=.05); hose = b.stuff("hose", "#b5ab96", "knit", scale=.35, depth=.4, sheen=.45, wear=.1); vel = b.stuff("breeches", "#44202c", "fur", scale=.4, depth=.2, sheen=1., wear=.2); shoe = b.stuff("leather", "#2f2321", "leather", "#5d4a40", stitch=1, sheen=.05, rough=.32, wear=.2); brass = b.stuff("metal", "#c9a251", "steel", metal=.6, sheen=0, rough=.32, scale=.6, depth=.4, wear=.2); H, Nk, k = JAZ(b)
    trousers(b, hose, 1.95, unseen=lambda at: (at["leg"] < 1.095) & (at["C"][:, 1] < 1.2), tri=700, ease=.0025, full=0, knee=0, hemw=0, grow=1.0, creases=.3); shoes(b, shoe, shoe, 1.9, heel=.030, metal=brass, buckle=True, tri=700); breeches(b, vel, end=1.12, tri=700, ease=.008, full=.010); d = shirt(b, linen, tri=450, unseen=under(1.44), end=1.78, metal=None, v=None, body=.006, full=.030, puff=(1., 1.5), cuffs=False); stand_collar(b, d, linen, h=.040 * k, th=.002, low=1.3); vest(b, sat, brass, vy=1.32, hem=.90, tri=650, nb=9, points=.02); cravat(b, linen)
    c = coat(b, broc, None, brass, length=.55, sleeve=1.58, open_=lambda y: lerp(y, (1.46, .052), (1.3, .075), (1.1, .085), (1.0, .10)), ease=.014, sleeve_ease=.012, cuffs=.12, cuff_flare=.22, collar_=None, tri=2600, bend=3.4, flaps=True, nb=8, slim=.5, flare=lambda a: .12 + .50 * smooth(.4, 1.5, a)); stand_collar(b, c, broc, h=.030 * k, trim=gold, low=1.40, th=.004)
    for sd, (P, D, W) in front_edges(b, c).items():                                              # gold braid down both fronts
        for off, wd in ((.012, .010),): keep = P[:, 1] > P[:, 1].min() + .030; q, n, w = c.surf.snap(P[keep] + D[keep] * off, .0052); q = fair(q, 3); s = D[keep]; b.slab(np.stack([q - s * wd / 2, q + s * wd / 2]), gold, w, N_=np.tile(n, (2, 1, 1)), th=.002)
    for q in "LR":
        hd, el = b.J[INDEX[f"hand_{q}"]], b.J[INDEX[f"forearm_{q}"]]; lp, _ = d.loop(near=hd * .8 + el * .2); p, w = resample(d.Y[lp], 28, True, d.W[lp]); w /= w.sum(1, keepdims=True); c0 = p.mean(0); ax = unit(hd - el); o = p - c0; o -= np.outer(o @ ax, ax); o = unit(o); a = np.arange(28) * 2 * np.pi / 28; b.flange(p, o, np.broadcast_to(ax, p.shape), np.array([np.stack([.001 + .020 * t ** 1.2 + .005 * t * np.sin(a * 8), np.full(28, .055 * t)], 1) for t in (-.1, .2, .6, 1.)]), linen, w, closed=True, th=.001)


@recipe
def ruperlan(b):
    b.lining = "#2a2430"; skirted(b)
    dark = b.stuff("robe", "#3a3540", "homespun", "#58505f", scale=.9, depth=1.1, stitch=0, sheen=.55, wear=1., vary=1.); under = b.stuff("under", "#4d3a34", "homespun", "#372924", scale=.7, stitch=0, sheen=.4, wear=.8); hide = b.stuff("leather", "#30241f", "leather", "#6d5640", stitch=1, sheen=.05, wear=1.); bone = b.stuff("metal", "#8f8570", "leather", scale=1.8, sheen=0, rough=.5, wear=.6); H, Nk, k = JAZ(b); rg = np.random.default_rng(5); ph = rg.uniform(0, 6, 8)
    rag = lambda amp, L: (lambda Y, at: at["depth"] > L - amp * (.5 + .30 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 11 + ph[0]) + .30 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 23 + ph[1]) + .35 * np.abs(np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 37 + ph[2]))))
    shoes(b, hide, hide, 1.8, heel=.004, tri=400); robe(b, under, length=.92, waist=1.05, sleeve=1.90, ease=.010, sleeve_ease=.008, flare=.20, tri=1300, bend=1.4, shin=.5, tear=rag(.10, .92 * k))
    robe(b, dark, length=.96, waist=1.05, sleeve=1.88, opening=lambda y: lerp(y, (1.46, .03), (1.3, .045), (1.05, .06)), ease=.024, sleeve_ease=.03, bell=.055, flare=.30, tri=3700, bend=1.1, shin=.5, fullness=1.2, tear=rag(.17, .96 * k), creases=1.4, vent=[(np.pi - .01, .45)], mu=.2); bl = belt(b, H[1] + .09 * k, hide, bone, width=.04); pouch(b, bl, 1.1, hide, bone, w=.08, h=.10); hood(b, dark, tri=1100, ease=.032, out=.045, face=.05, peak=.05, chin=140, low=.05, neck_=.07)
    shawl(b, dark, radius=(.050, .27), tri=1300, gap_=.12, front=.12, back=.20, wrinkle=1.4, tear=lambda Y, at: np.linalg.norm((Y - b.J[INDEX["neck"]]) * [1, 1, 1], axis=1) > .33 * k + .035 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 13 + ph[3]) + .02 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 31))
    a = np.linspace(-1, 1, 11); P = [[.10 * k * x, Nk[1] - .06 * k - .20 * k * np.sqrt(1 - x * x * .97), .25] for x in a]; q = fair(resample(np.array(P), 30, False)[0], 2); q, n, w = b.surf().snap(q, .005); b.tube(q, .002, hide, w, seg=4); [b.solid(*tusk(q[i], n[i], .034 * k), bone, w[i]) for i in range(6, 25, 3)]


@recipe
def orc(b):
    b.lining = "#3f2c1e"
    hide = b.stuff("kilt", "#6b5138", "fur", scale=.9, depth=1.1, sheen=.6, wear=1., vary=1.); lea = b.stuff("leather", "#4b3222", "leather", "#94704a", stitch=1, sheen=.05, wear=1., vary=1., scale=1.6); iron = b.stuff("metal", "#76736e", "steel", metal=.55, sheen=0, rough=.5, scale=1.4, depth=1.3, wear=.8); rag = b.stuff("wraps", "#8a7a5c", "homespun", scale=1.1, sheen=.3, wear=1.); bone = b.stuff("bone", "#b5a684", "leather", scale=2.5, sheen=0, rough=.45, wear=.8); H, Nk, k = JAZ(b); ph = np.random.default_rng(3).uniform(0, 6, 4)
    cut = lambda Y, at: at["depth"] > .40 * k - .10 * k * (.4 + .35 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 7 + ph[0]) + .3 * np.sin(np.arctan2(Y[:, 0], Y[:, 2]) * 17 + ph[1]))
    for q in "LR": wraps(b, rag, q, 1.55, 1.98, 6, width=.05 * k, lift=.006); wraps(b, rag, q, 1.70, 1.96, 3, limb="arm", width=.05 * k, lift=.005)
    b.solid_feet = False; gown_skirt(b, lea, y=1.0, length=.38, flare=.30, fullness=1.1, gather=.2, tri=900, bend=5., vent=None) if False else gown_skirt(b, lea, y=1.0, length=.36, flare=.26, fullness=1.05, gather=.2, tri=900, bend=5.); gown_skirt(b, hide, y=1.02, length=.40, flare=.36, fullness=1.15, gather=.3, tri=1500, bend=4., tear=cut, ease=.016); y = H[1] + .045 * k
    for at in (0., np.pi): panel_down(b, lea, y, width=.20 * k, length=.52 * k, at=at, spread=.05, tri=350, gather=0, cols=11, bend=9.)
    bl = belt(b, y, lea, iron, width=.095 * k, th=.007, buckle="plate", tail=False, bw=.12 * k); P, out, W = bl; a = np.arctan2(out[:, 0], out[:, 2])
    for t in np.linspace(.45, 5.8, 13): i = int(np.argmin(np.abs(((a - t + np.pi) % (2 * np.pi)) - np.pi))); b.dome(P[i] + out[i] * .002, out[i], iron, W[i], r=.013 * k, h=.010 * k, seg=8)
    st = [[.17 * k, H[1] + .10 * k, .2], [.05 * k, H[1] + .26 * k, .3], [-.08 * k, H[1] + .40 * k, .3], [-.15 * k, Nk[1] - .04 * k, .10], [-.14 * k, Nk[1] - .04 * k, -.10], [.0, H[1] + .34 * k, -.3], [.15 * k, H[1] + .16 * k, -.2], [.24 * k, H[1] + .10 * k, .0]]; P, n, w = strap(b, st, lea, width=.060 * k, lift=.005, th=.006, k=40, closed=True); [b.dome(P[i], n[i], iron, w[i], r=.012 * k, h=.009 * k, seg=8) for i in range(0, 40, 3)]
    for q in "LR": g = gauntlet(b, q, lea, width=.16 * k, flare=.14, lift=.008, th=.006, k=20); wq = np.zeros(len(b.J)); wq[INDEX[f"forearm_{q}"]] = 1; [b.tube(g[i] + (g[i] - g[i].mean(0)) * .02, .005 * k, iron, wq, seg=5, closed=True) for i in (0, 4)]
    q = fair(resample(np.array([[.17 * k * x, Nk[1] - .05 * k - .13 * k * np.sqrt(1 - x * x * .97), .35] for x in np.linspace(-1, 1, 11)]), 30, False)[0], 2); q, n, w = b.surf().snap(q, .006); b.tube(q, .004 * k, lea, w, seg=5); [b.solid(*tusk(q[i], n[i], .055 * k * (1.3 - abs(i - 15) / 22)), bone, w[i]) for i in range(5, 27, 4)]


def tusk(p, n, L, seg=6):
    """A tooth hanging on a cord."""
    t = np.linspace(0, 1, 5); c = p + np.outer(t, -Y_ * L) + np.outer(t ** 2 * L * .25, n); r = L * .17 * np.sqrt(1 - t * .98); s = unit(np.cross(Y_, n)); X = np.concatenate([[c[i] + (s * np.cos(a) + n * np.sin(a)) * r[i] for a in np.arange(seg) * 2 * np.pi / seg] for i in range(5)]); return X, [t_ for i in range(4) for j in range(seg) for t_ in ([i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + j], [i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j])]


@recipe
def sister(b):
    b.lining = "#3a3530"; skirted(b)
    habit = b.stuff("habit", "#4a4540", "twill", "#33302c", scale=.9, stitch=1, sheen=.5, wear=.4); scap = b.stuff("scapular", "#8d8470", "twill", "#6b634f", scale=.9, stitch=1, sheen=.45, wear=.4); linen = b.stuff("wimple", "#c4bdac", "linen", "#a29a86", stitch=1, sheen=.25, wear=.1); veil = b.stuff("veil", "#3a3733", "twill", "#282623", scale=.9, stitch=1, sheen=.5, wear=.3); hide = b.stuff("leather", "#3b2a1f", "leather", "#7a5d3e", stitch=1, sheen=.05, wear=.6); rope = b.stuff("rope", "#a0946f", "homespun", scale=.4, depth=1.4, sheen=.3); H, Nk, k = JAZ(b)
    shoes(b, hide, hide, 1.88, heel=.006, tri=400); robe(b, habit, length=.93, waist=1.06, sleeve=1.90, ease=.012, sleeve_ease=.018, bell=.028, flare=.30, tri=3000, bend=1.5, fullness=1.25, gather=.5, belt_pin=True, shin=.45); s = top(1.03, 0, inset=.085, wide=.0, drop=.0); b.cloth(s, scap, .020, bond="all", grow=1.01, bend=1.6, pin=lambda s: (neckline(s) < .013).astype(float), skirt=dict(length=.76 * k, flare=.16, vent=[(np.pi / 2, .0), (-np.pi / 2, .0)], gores=(-1.57, 1.57), shin=.45), tri=1200)
    P, out = girdle(b, H[1] + .10 * k, 0, 40, .006); W = hip_weights(b, P); b.tube(P, .006, rope, W, seg=5, closed=True); shawl(b, linen, radius=(.045, .17), tri=700, front=.08, back=.05, bend=.8); hood(b, linen, tri=700, ease=.008, face=.055, chin=158, low=.02); hood(b, veil, tri=900, ease=.018, face=.045, chin=95, neck_=.0); veil_back(b, veil)


def veil_back(b, reg, length=.42):
    c, rx, ry, rz = head_box(b); cols, rows = 25, 20; a = np.linspace(np.radians(62), np.radians(298), cols); d = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); G = np.stack([c + d * [rx + .024, 0, rz + .024] * (1 + .55 * t) + Y_ * (.02 - length * t) for t in np.linspace(0, 1, rows)]); pin = np.zeros((rows, cols)); pin[0] = 1; P = G.reshape(-1, 3); W = np.zeros((len(P), len(b.J))); m = smooth(b.J[INDEX["neck"]][1] - .06, b.J[INDEX["head"]][1] + .05, P[:, 1]); W[:, INDEX["head"]] = m; W[:, INDEX["chest"]] = 1 - m; b.panel(G, reg, pin, W=W, tri=900, bend=1., thick=.008)


@recipe
def helmet(b):
    """The builder's cap on its own: riveted leather and steel."""
    lea = b.stuff("leather", "#6a4629", "leather", "#b08a55", stitch=2, sheen=.05, wear=1., scale=1.2, vary=.9); steel = b.stuff("metal", "#9b9ea3", "steel", metal=.6, sheen=0, rough=.40, scale=.8, depth=.9, wear=.7); felt = b.stuff("felt", "#7c6f5a", "fur", scale=.4, depth=.3, sheen=.8); b.size = 512; c, rx, ry, rz = head_box(b); X, Z = rx + .016, rz + .017; y0 = -.012; w = np.zeros(len(b.J)); w[INDEX["head"]] = 1; tp = ry + .022
    dome_ = [(np.cos(a), y0 + .018 + (tp - y0 - .018) * np.sin(a)) for a in np.radians([0, 14, 28, 42, 56, 70, 82])]; G, a = lathe(b, [(1.0, y0)] + dome_, lea, c, X, Z, tilt=-7, k=32, th=.004); brim = lambda a, t, P: P + np.stack([0 * a, -.010 * np.cos(a) * (1 - t) ** 1, (.030 * smooth(-.2, 1, np.cos(a)) - .004) * (1 - t)], 1); lathe(b, [(1.0 + .022 / X, y0 - .006), (1 + .014 / X, y0 + .001), (1.012, y0 + .008), (1.004, y0 + .014)], lea, c, X, Z, tilt=-7, k=32, th=.004, wob=brim)
    R = rot([1, 0, 0], -7); lathe(b, [(1.018, y0 + .012), (1.026, y0 + .020), (1.024, y0 + .032), (1.008, y0 + .040)], steel, c, X, Z, tilt=-7, k=32, th=.002)
    for an in (0, np.pi / 2): # crossed steel straps over the crown
        t = np.linspace(-1, 1, 19); s = np.sin(t * 1.45); u = np.array([np.sin(an), 0, np.cos(an)]); v = np.array([np.cos(an), 0, -np.sin(an)]); rad = X * abs(np.sin(an)) + Z * abs(np.cos(an)); q = np.outer(s * rad * 1.02, u) + np.outer(y0 + .018 + (tp - y0 - .018) * np.cos(t * 1.45) * 1.02 + .003, Y_); n = unit(np.outer(s / rad, u) + np.outer(np.cos(t * 1.45) / (tp - y0), Y_)); b.slab(np.stack([(q + v * x * .013 + n * z) @ R.T + c for x, z in ((1, 0), (0, .002), (-1, 0))]), steel, w, N_=np.tile(n @ R.T, (3, 1, 1)), th=.0025); [b.dome((q[i] + n[i] * .003) @ R.T + c, n[i] @ R.T, steel, w, r=.0055, h=.004, seg=7) for i in (2, 5, 9, 13, 16)]
    for i in range(0, 32, 4): p = np.array([np.sin(a[i]) * X * 1.027, y0 + .026, np.cos(a[i]) * Z * 1.027]) @ R.T + c; b.dome(p, unit(np.array([np.sin(a[i]), 0, np.cos(a[i])])), steel, w, r=.0055, h=.004, seg=7)
    lathe(b, [(.99, y0 + .010), (.985, y0 - .006), (.97, y0 - .008)], felt, c, X, Z, tilt=-7, k=24, th=.004); chin(b, lea, c, X, y0 + .01)
