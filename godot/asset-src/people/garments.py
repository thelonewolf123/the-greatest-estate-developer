"""Clothes for every person of the barony.

    from garments import outfit
    o = outfit(person, "lloyd", out_dir)        # {"prims", "hide", "params", "normal", ...}
    person.skin(keep=~o["hide"][:N]); [person.add("Clothes", p) for p in o["prims"]]

Each outfit is a short recipe over the pieces below: tops, coats, trousers,
skirts, aprons, collars, cuffs, belts, boots, hats. All of them are cut on the shared fitting shell, so a
recipe fits a man, a woman, a child or an orc. See garments_core.py for how a
piece becomes cloth and garments_geo.py for the surface tools."""
import numpy as np
from garments_wardrobe import *


CROWD = {"labourer", "baker", "tradesman", "merchant", "elder", "maid", "goodwife", "worker_f", "child", "guard", "sister"}      # light builds: coarser trims, 512 px


TRIM = {"lloyd": .80, "lender": .84, "knight": .68, "merchant": .62, "baker": .85, "javier": .96, "guard": .92, "sister": .80, "maid": .93, "lacona": .95, "suho": .95}                                          # keeps the busiest outfits inside their triangle budget


def outfit(person, name, out_dir, palette=None, detail=1., size=None, tag=None):
    """tag: file name stem of the baked map. The map belongs to this body, so two people in the same outfit need two tags."""
    low = name in CROWD; f = TRIM.get(name, 1.) * (.78 if low else 1.); b = Bench(person, palette, detail * f); b.res = .66 if low else min(1., .25 + .75 * f); np.random.seed(3); OUTFITS[name](b); size = size or getattr(b, "size", 512 if low else 1024); prim, tex = b.finish(tag or name, out_dir, size)
    return {"prims": [prim], "hide": b.hidden(), "params": b.params(), "normal": tex, "triangles": len(prim["tri"]), "headgear": getattr(b, "headgear", None), "brim": getattr(b, "brim", None), "bench": b}
