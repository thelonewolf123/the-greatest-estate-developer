"""Looks through finished people for scraps of cloth that hang between an arm and the body
(a pocket flap whose corner landed on the cuff) and takes those faces out of the file.
  python mend.py ../../assets/people/lloyd.glb ...        (add --dry to look only)"""
import json, struct, sys
import numpy as np

LOW = ("forearm", "hand", "thumb", "index", "middle", "ring", "pinky")
SIZE = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}


def mend(path, dry):
    f = bytearray(open(path, "rb").read()); n = struct.unpack("<I", f[12:16])[0]; j = json.loads(f[20:20 + n]); base = 28 + n; found = 0

    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(f, SIZE[a["componentType"]], a["count"] * k, base + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    names = [j["nodes"][i]["name"] for i in j["skins"][0]["joints"]]; low = np.array([x.startswith(LOW) for x in names])
    for m in j["meshes"]:
        for p in m["primitives"]:
            if j["materials"][p["material"]]["name"] != "Cloth": continue
            P, J, W, T = acc(p["attributes"]["POSITION"]), acc(p["attributes"]["JOINTS_0"]).astype(int), acc(p["attributes"]["WEIGHTS_0"]).astype(float), acc(p["indices"]); t = T.reshape(-1, 3).astype(int)
            w = (W * low[J]).sum(1) / W.sum(1); _, inv = np.unique(P.round(5), axis=0, return_inverse=True); inv = inv.reshape(-1); par = np.arange(inv.max() + 1)

            def find(x):
                while par[x] != x: par[x] = par[par[x]]; x = par[x]
                return x
            for q in inv[t]:
                a = find(q[0])
                for b in q[1:]: par[find(b)] = a
            comp = np.array([find(x) for x in range(len(par))])[inv]; far = w[t].max(1) - w[t].min(1) > .9; far &= np.array([(comp == c).sum() < 400 for c in comp[t[:, 0]]]) if far.any() else False
            for c in np.unique(comp[t[far, 0]]):
                bad = (comp[t[:, 0]] == c) & (w[t].max(1) > .5); found += bad.sum(); print(f"{path.split('/')[-1]}: {bad.sum()} faces of a scrap of {(comp == c).sum()} points at", P[comp == c].mean(0).round(2).tolist())
                if not dry: d = T.reshape(-1, 3).copy(); d[bad] = 0; a = j["accessors"][p["indices"]]; v = j["bufferViews"][a["bufferView"]]; o = base + v.get("byteOffset", 0) + a.get("byteOffset", 0); f[o:o + d.nbytes] = d.tobytes(); T = acc(p["indices"])
    if found and not dry: open(path, "wb").write(f)


if __name__ == "__main__":
    for x in sys.argv[1:]:
        if x != "--dry": mend(x, "--dry" in sys.argv)
