"""Paints the estate's tiling materials.
    /opt/bpyenv/bin/python asset-src/realism/skins.py [name name ...]      (all of them without names)
Pictures go to $ESTATE_SKINS; tools/realism/pack_skins.gd packs them for the game."""
import sys, time
import skins_wall, skins_wood
MODULES = [skins_wall, skins_wood]
for extra in ("skins_street", "skins_roof", "skins_small"):
    try: MODULES.append(__import__(extra))
    except ModuleNotFoundError as e:
        if e.name != extra: raise
ORDER = ["plaster", "oak", "rubble", "clay", "cobble", "mud", "boards", "ashlar", "roof", "slate", "thatch", "plaster_worn", "brick", "paint", "iron", "linen",
    "gravel", "flags", "rock", "brass", "straw", "wicker", "bark", "leather", "smooth", "crust"]
if __name__ == "__main__":
    for name in sys.argv[1:] or ORDER:
        fn = next((getattr(m, name) for m in MODULES if hasattr(m, name)), None)
        if fn is None: print("no painter for", name); continue
        t = time.time(); fn(); print("   %.0f s" % (time.time() - t), flush=True)
