"""Second step after people.py: turns the anatomical heads into drawn ones.

    python3 manhwa.py [files...]          # needs numpy only; default: every person and head in assets/people

Works on the finished .glb files in place, once each (a mark in the file says it is done; to start again,
take the file from git or run people.py). Two things happen:

- face(): every part of the head goes through one smooth map, so seams stay shut and blend shapes keep
  working: larger, taller eyes, a small nose, a narrower mouth and jaw, lids a little further open, and
  rounder shading normals so that the shadow falls in one clean shape.
- locks(): the four leads trade their strand cards for solid, tapering locks (hair_locks.py), which can
  carry an ink line.
"""
import json, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../../assets/people")
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class File:
    """A .glb whose accessors can be read, overwritten in place, or added."""
    def __init__(self, path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
        self.path = path; self.j = json.loads(b[20:20 + n]); self.bin = bytearray(b[28 + n:])

    def get(self, i):
        a = self.j["accessors"][i]; v = self.j["bufferViews"][a["bufferView"]]; k = WIDE[a["type"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        r = np.frombuffer(bytes(self.bin[at:at + a["count"] * k * np.dtype(CT[a["componentType"]]).itemsize]), CT[a["componentType"]])
        return r.reshape(-1, k).copy() if k > 1 else r.copy()

    def put(self, i, r):
        a = self.j["accessors"][i]; v = self.j["bufferViews"][a["bufferView"]]; r = r.astype(CT[a["componentType"]])
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0); raw = r.tobytes(); self.bin[at:at + len(raw)] = raw
        if "min" in a: a["min"], a["max"] = r.min(0).tolist(), r.max(0).tolist()

    def add(self, r, kind, target, norm=False, minmax=False):
        while len(self.bin) % 4: self.bin.append(0)
        ct = {np.dtype(v): k for k, v in CT.items()}[r.dtype]
        self.j["bufferViews"].append({"buffer": 0, "byteOffset": len(self.bin), "byteLength": r.nbytes, "target": target}); self.bin += r.tobytes()
        a = {"bufferView": len(self.j["bufferViews"]) - 1, "componentType": ct, "count": len(r), "type": kind}
        if norm: a["normalized"] = True
        if minmax: a["min"], a["max"] = np.atleast_1d(r.min(0)).tolist(), np.atleast_1d(r.max(0)).tolist()
        self.j["accessors"].append(a); return len(self.j["accessors"]) - 1

    def mesh(self, name):
        for m in self.j["meshes"]:
            if m["name"] == name: return m

    def mat(self, p): return self.j["materials"][p["material"]]["name"]

    def bones(self):
        s = self.j["skins"][0]; ib = self.get(s["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        return {self.j["nodes"][n]["name"]: np.linalg.inv(ib[i])[:3, 3] for i, n in enumerate(s["joints"])}

    def squeeze(self):
        """Drop what nothing points at any more."""
        keep = {}; used = set()
        def use(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("indices", "inverseBindMatrices", "input", "output") and isinstance(v, int): used.add(v)
                    elif k in ("attributes",) or (k == "targets"):
                        for d in (v if isinstance(v, list) else [v]): used.update(d.values())
                    else: use(v)
            elif isinstance(o, list): [use(x) for x in o]
        for k in ("meshes", "skins", "animations"): use(self.j.get(k, []))
        nb, bv, ac = bytearray(), [], []
        for i in sorted(used):
            a = dict(self.j["accessors"][i]); v = dict(self.j["bufferViews"][a["bufferView"]])
            while len(nb) % 4: nb.append(0)
            at = v.get("byteOffset", 0); v["byteOffset"] = len(nb); nb += self.bin[at:at + v["byteLength"]]
            a["bufferView"] = len(bv); bv.append(v); keep[i] = len(ac); ac.append(a)
        def turn(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("indices", "inverseBindMatrices", "input", "output") and isinstance(v, int): o[k] = keep[v]
                    elif k == "attributes" or k == "targets":
                        for d in (v if isinstance(v, list) else [v]):
                            for q in d: d[q] = keep[d[q]]
                    else: turn(v)
            elif isinstance(o, list): [turn(x) for x in o]
        for k in ("meshes", "skins", "animations"): turn(self.j.get(k, []))
        self.bin, self.j["bufferViews"], self.j["accessors"] = nb, bv, ac

    def save(self):
        self.squeeze()
        while len(self.bin) % 4: self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        js = json.dumps(self.j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
        with open(self.path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(self.bin))); f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack("<II", len(self.bin), 0x004E4942)); f.write(self.bin)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# How far each kind of head goes: eyes (magnified), tall (and stretched upright), jaw, nose, mouth, open (lids)
STYLE = {"": dict(eyes=1.34, tall=1.12, jaw=.13, nose=.42, mouth=.90, open=.30),
         "lloyd": dict(eyes=1.36, tall=1.12, jaw=.17, nose=.46, mouth=.94, open=.38),
         "javier": dict(eyes=1.38, tall=1.08, jaw=.20, nose=.46, mouth=.84, open=.18),
         "baroness": dict(eyes=1.42, tall=1.14, jaw=.17, nose=.52, mouth=.82, open=.30),
         "baron": dict(eyes=1.42, tall=1.14, jaw=.10, nose=.40, mouth=.92, open=.50),
         "old": dict(eyes=1.24, tall=1.06, jaw=.04, nose=.18, mouth=.94, open=.15),
         "rough": dict(eyes=1.20, tall=1.04, jaw=.02, nose=.12, mouth=1.0, open=.20)}
WHO = {"lloyd": "lloyd", "lloyd_shirt": "lloyd", "javier": "javier", "baron": "baron", "baroness": "baroness",
       "head_mother": "old", "head_e1": "old", "head_e2": "old", "head_g1": "old", "head_publican": "rough", "head_shylo": "rough",
       "head_mitrosh": "rough", "head_neumann": "rough", "head_ulrich": "rough", "head_lacona": "rough", "head_curno": "rough",
       "head_akush": "rough", "head_arosh": "baron", "head_orc": "rough", "head_smith": "rough"}


def landmarks(f):
    b = f.bones(); L, R = b["eye_L"], b["eye_R"]
    skin = [p for p in f.mesh("Face")["primitives"] if f.mat(p) == "Skin"][0]
    v = f.get(skin["attributes"]["POSITION"]); mouth = [p for p in f.mesh("Face")["primitives"] if f.mat(p) == "Mouth"][0]
    m = f.get(mouth["attributes"]["POSITION"]); e = abs(L[0] - R[0]) / 2; mid = (L + R) / 2
    near = v[(np.abs(v[:, 0]) < .4 * e) & (v[:, 1] < mid[1] - .5 * e) & (v[:, 1] > mid[1] - 2.2 * e)]
    return dict(L=L, R=R, e=e, mid=mid, nose=near[near[:, 2].argmax()], mouth=np.array([0, m[:, 1].mean(), m[:, 2].max()]), chin=v[(np.abs(v[:, 0]) < .3 * e), 1].min())


def warp(p, k, s):
    """The one map every vertex of the head goes through."""
    e = k["e"]; q = p.copy()
    # eyes: magnified about each eyeball, fading out over brow and cheek
    for c in (k["L"], k["R"]):
        d = p - c; r = np.linalg.norm(d / np.array([1.0, 1.05, 1.0]), axis=1) / e; w = 1 - step(.52, 1.62, r)
        q += d * (np.array([s["eyes"], s["eyes"] * s["tall"], s["eyes"]]) - 1) * w[:, None]
    # nose: pressed back towards the cheeks, narrower, a little shorter
    n = k["nose"]; d = (p - n) / (e * np.array([.62, .95, .9])); w = np.exp(-(d ** 2).sum(1) * .9)
    flat = n[2] - .62 * e
    q[:, 2] -= w * s["nose"] * np.maximum(p[:, 2] - flat, 0); q[:, 0] *= 1 - .30 * w * (s["nose"] / .45); q[:, 1] += .10 * e * w * (s["nose"] / .45)
    # mouth: narrower and a hair lower
    m = k["mouth"]; d = (p - m) / (e * np.array([1.2, .55, 1.1])); w = np.exp(-(d ** 2).sum(1))
    q[:, 0] *= 1 - (1 - s["mouth"]) * w
    # jaw: tapers towards the chin; the neck below is left alone
    y = (p[:, 1] - k["chin"]) / e; w = step(3.3, .7, y) * step(-1.3, .1, y) * step(-1.6, .4, (p[:, 2] - k["mid"][2]) / e + 2.2)
    q[:, 0] *= 1 - s["jaw"] * w * step(.25, 1.0, np.abs(p[:, 0]) / e)
    return q


def turned(p, n, k, s, h=2e-4):
    """Normals carried through the map."""
    J = np.stack([(warp(p + np.eye(3)[i] * h, k, s) - warp(p - np.eye(3)[i] * h, k, s)) / (2 * h) for i in range(3)], 2)
    r = np.einsum("nij,nj->ni", np.linalg.inv(J).transpose(0, 2, 1), n); return r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-9)


def face(f, who):
    k = landmarks(f); s = STYLE[WHO.get(who, "")]; e = k["e"]
    names = f.mesh("Face")["extras"]["targetNames"]
    for m in f.j["meshes"]:
        if m["name"] == "Clothes": continue
        for p in m["primitives"]:
            a = p["attributes"]; v = f.get(a["POSITION"]).astype(float); n = f.get(a["NORMAL"]).astype(float)
            near = (v[:, 1] > k["chin"] - 1.5 * e)
            if not near.any(): continue
            v0, n0 = v.copy(), n.copy()
            t = p.get("targets", [])
            if "Wide" in names and t and s["open"]:
                w = t[names.index("Wide")]; v0 = v + f.get(w["POSITION"]) * s["open"]; n0 = n + f.get(w["NORMAL"]) * s["open"]
            elif t and "Blink" in names and s["open"]:
                w = t[names.index("Blink")]; v0 = v - f.get(w["POSITION"]) * s["open"] * .22; n0 = n
            v1 = np.where(near[:, None], warp(v0, k, s), v0); n1 = np.where(near[:, None], turned(v0, n0, k, s), n0)
            if f.mat(p) == "Skin" and m["name"] in ("Face", "Scalp"):
                # one clean shadow shape: lean the normals towards a plain egg
                c = k["mid"] + np.array([0, -.6 * e, -2.6 * e]); g = (v1 - c) / np.array([2.35, 3.6, 2.9]) ** 2
                g /= np.linalg.norm(g, axis=1, keepdims=True); amount = .74 * step(k["chin"] - .2 * e, k["chin"] + 1.2 * e, v1[:, 1])
                nose = np.exp(-(((v1 - k["nose"]) / (e * .8)) ** 2).sum(1)); amount *= 1 - .08 * nose
                n1 = n1 * (1 - amount[:, None]) + g * amount[:, None]; n1 /= np.linalg.norm(n1, axis=1, keepdims=True)
            for i, d in enumerate(t):
                full = v + f.get(d["POSITION"])
                # a shape's far end stays where it was meant to go (a shut lid must still shut)
                f.put(d["POSITION"], np.where(near[:, None], warp(full, k, s), full) - v1)
            f.put(a["POSITION"], v1); f.put(a["NORMAL"], n1)
            if f.mat(p) == "HairLash":          # tell the pen which lid it draws: the upper cards have four rows, the lower three
                c = f.get(a["COLOR_0"]); c[:, 1] = 0; half = len(c) // 2
                for s0 in (0, half): c[s0:s0 + half * 4 // 7, 1] = 255
                f.put(a["COLOR_0"], c)


def files():
    r = []
    for d in ("", "later"):
        for n in sorted(os.listdir(os.path.join(OUT, d))):
            if n.endswith(".glb") and (n.startswith("head_") or n[:-4] in WHO): r.append(os.path.join(OUT, d, n))
    return r


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    import hair_locks
    for path in sys.argv[1:] or files():
        f = File(path); who = os.path.basename(path)[:-4]
        if f.j["asset"].get("extras", {}).get("manhwa"): print("done before:", who); continue
        face(f, who)
        if who in hair_locks.STYLES: hair_locks.dress(f, who, landmarks(f))
        f.j["asset"].setdefault("extras", {})["manhwa"] = 1
        f.save(); print("drawn:", who, len(f.bin) // 1024, "KB")
