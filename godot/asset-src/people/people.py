"""The cast: who everybody is, written down as bodies, faces, hair and clothes.

    python people.py lloyd javier          build these
    python people.py                       build everyone

Writes assets/people/<id>.glb, <id>_cloth.webp and one entry per person in
assets/people/cast.json, which scripts/people/figure.gd reads. Looks follow the
novel (godot/story-src/novel/facts.md); the designs themselves are ours."""
import json, os, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor

OUT = os.environ.get("PEOPLE_OUT") or os.path.abspath(os.path.join(os.path.dirname(__file__), "../../assets/people"))
W, A, F = "caucasian", "asian", "african"

# hair colours: roots, tips
HAIR = dict(jet=("#16130f", "#2b2624"), black=("#1d1916", "#37302c"), dark=("#261b15", "#3f2e24"), brown=("#33231a", "#553c2b"), auburn=("#381f16", "#5e3826"), red=("#4e2515", "#7b4025"),
            blond=("#7d6240", "#b0905f"), sand=("#6a5438", "#97784f"), grey=("#6e6760", "#98908a"), white=("#9a948c", "#bdb7ae"), silver=("#55534f", "#a3a09a"), ash=("#4b443d", "#7a7068"))

CAST = {}
def person(id, **k): CAST[id] = k


# ---- the household
person("lloyd", arms=True, height=1.80, skin="man_young", outfit="lloyd", hair="sleek2", colour="jet", brow="soft", shadow=.3, open=.12, shine=1.5, lash="soft", iris="#4a2f1a", tone="#fff6ee",
       macro=dict(gender=1, age=.46, muscle=.54, weight=.46, height=.6, proportions=.65, race={W: .72, A: .28}),
       head=1.07,
       face={"torso/torso-scale-horiz": -.25, "head/head-oval": .35, "chin/chin-jaw-drop": .10, "chin/chin-width": -.10, "chin/chin-prominent": .18, "cheek/cheek-bones": .30, "cheek/cheek-volume": -.35, "eyes/eye-scale": .18, "eyes/eye-corner2": .22, "eyes/eye-height2": .10, "nose/nose-hump": .10, "nose/nose-width1": -.12, "nose/nose-scale-horiz": -.18, "nose/nose-point": .10, "mouth/mouth-angles": .22, "mouth/mouth-scale-horiz": .16, "mouth/mouth-lowerlip-volume": .10, "eyebrows/eyebrows-angle": .15, "neck/neck-scale-horiz": .1, "forehead/forehead-scale-vert": -.35})
person("lloyd_shirt", arms=False, like="lloyd", outfit="lloyd_shirt", names=["Lloyd"])
person("javier", height=1.88, skin="man_young", outfit="javier", hair="fringe", colour="silver", brow="soft", lash="soft", brow_dark=.8, iris="#3f6684", tone="#fffaf8", red=.86,
       motions=dict(Walk="WalkProud"), open=None, gear=[["Scabbard", "hips", [.220, -.02, -.005], [24, 0, 5]], ["Sword", "hips", [.220, .077, .038], [114, 0, 5]]],
       macro=dict(gender=1, age=.44, muscle=.56, weight=.44, height=.75, proportions=.75, race={W: 1.}),
       head=1.07,
       face={"torso/torso-scale-horiz": -.25, "head/head-oval": .55, "chin/chin-width": -.22, "chin/chin-jaw-drop": -.10, "chin/chin-prominent": .12, "cheek/cheek-bones": .42, "cheek/cheek-volume": -.45, "eyes/eye-scale": .16, "eyes/eye-corner2": .30, "eyes/eye-height1": -.1, "nose/nose-scale-horiz": -.30, "nose/nose-width2": -.2, "nose/nose-curve": -.05, "nose/nose-greek": .15, "nose/nose-point": .12, "mouth/mouth-scale-horiz": -.06, "mouth/mouth-lowerlip-volume": .15, "mouth/mouth-cupidsbow": .2, "eyebrows/eyebrows-angle": .28, "eyebrows/eyebrows-trans": -.1, "forehead/forehead-scale-vert": -.2})
person("baron", height=1.78, skin="man_mid", outfit="baron", hair="sidepart", colour="ash", grey=.25, beard="boxed", beard_colour="ash", brow="thick", lash="short", iris="#5a4022", red=.94, rest="warm", motions=dict(Idle="Listen"),
       macro=dict(gender=1, age=.66, muscle=.52, weight=.56, height=.55, proportions=.7, race={W: .8, A: .2}),
       face={"head/head-rectangular": .25, "chin/chin-jaw-drop": .1, "cheek/cheek-bones": .15, "eyes/eye-corner2": -.25, "eyes/eye-bag": .30, "nose/nose-hump": .25, "nose/nose-scale-vert": .1, "eyebrows/eyebrows-angle": -.25, "mouth/mouth-angles": .10})
person("baroness", height=1.66, skin="woman_mid", outfit="baroness", hair="chignon", colour="dark", grey=.16, brow="soft", lash="long", iris="#59584a", lips="#e9a79c", tone="#fff6ef", red=.92, head=1.05, rest="warm", motions=dict(Idle="IdleFolded", Walk="WalkF"),
       macro=dict(gender=0, age=.56, muscle=.42, weight=.46, height=.5, proportions=.95, race={W: .85, A: .15}),
       face={"head/head-oval": .55, "cheek/cheek-bones": .5, "cheek/cheek-volume": -.10, "forehead/forehead-scale-vert": -.30, "eyes/eye-scale": .30, "eyes/eye-height2": .12, "eyes/eye-corner2": .15, "nose/nose-scale-horiz": -.30, "nose/nose-width1": -.20, "nose/nose-hump": .06, "mouth/mouth-angles": .35, "mouth/mouth-upperlip-volume": .25, "mouth/mouth-lowerlip-volume": .25, "chin/chin-width": -.28, "chin/chin-jaw-drop": -.10, "eyebrows/eyebrows-angle": .15})

# ---- everybody else is put together in the game from a dressed body and a head cut for the same frame.
FACE7 = ("Blink", "Open", "Smile", "BrowUp", "BrowDown", "BrowSad", "Frown")
FRAMES = dict(
    man=dict(height=1.76, macro=dict(gender=1, age=.50, muscle=.55, weight=.50, height=.5, proportions=.6, race={W: 1.}), torso={"torso/torso-scale-horiz": -.15}),
    stout=dict(height=1.72, macro=dict(gender=1, age=.62, muscle=.48, weight=.86, height=.45, proportions=.4, race={W: 1.}), torso={"stomach/stomach-tone": -.4}),
    oldman=dict(height=1.68, macro=dict(gender=1, age=.88, muscle=.36, weight=.44, height=.4, proportions=.4, race={W: 1.}), torso={}),
    woman=dict(height=1.64, macro=dict(gender=0, age=.50, muscle=.42, weight=.50, height=.45, proportions=.65, race={W: 1.}), torso={}),
    oldwoman=dict(height=1.57, macro=dict(gender=0, age=.86, muscle=.36, weight=.52, height=.35, proportions=.4, race={W: 1.}), torso={}),
    child=dict(height=1.22, macro=dict(gender=.7, age=.27, muscle=.45, weight=.48, height=.5, proportions=.5, race={W: 1.}), torso={}),
    orc=dict(height=2.12, macro=dict(gender=1, age=.55, muscle=1., weight=.78, height=.8, proportions=.55, race={W: 1.}), torso={"torso/torso-scale-horiz": .6, "torso/torso-scale-depth": .5, "torso/torso-muscle-pectoral": 1., "torso/torso-muscle-dorsi": 1., "torso/torso-vshape": .7, "arms/upperarm-muscle": 1., "arms/upperarm-shoulder-muscle": 1., "arms/lowerarm-muscle": 1., "legs/upperleg-muscle": 1., "legs/lowerleg-muscle": 1., "legs/upperleg-scale-horiz": .9, "legs/upperleg-scale-depth": .9, "legs/lowerleg-scale-horiz": .9, "legs/lowerleg-scale-depth": .8, "legs/upperlegs-height": -.45, "legs/lowerlegs-height": -.45, "hip/hip-scale-horiz": .6, "feet/foot-scale": .8, "neck/neck-scale-horiz": 1., "neck/neck-scale-depth": .6}))
BODIES, HEADS = {}, {}
def body(frame, outfit, id=None, **k): BODIES[id or f"body_{frame}_{outfit}"] = dict(frame=frame, outfit=outfit, **k)
def head(id, frame, skin, style, colour, face=None, **k): HEADS["head_" + id] = dict(frame=frame, skin=skin, hair=style, colour=colour, face=face or {}, **k)
def who(id, body, head, **k): CAST[id] = dict(parts=["body_" + body, "head_" + head], **k)

for o in ("labourer", "tradesman", "guard", "knight"): body("man", o)
body("man", "lender"); body("man", "ruperlan"); body("man", "lacona")
body("stout", "tradesman"); body("stout", "merchant"); body("stout", "baker")
body("oldman", "elder"); body("oldman", "tradesman")
for o in ("maid", "goodwife", "worker_f", "sister"): body("woman", o)
body("oldwoman", "goodwife"); body("child", "child"); body("orc", "orc")


def F_(**k):
    """Short names for the face targets used below."""
    T = dict(jaw="chin/chin-width", drop="chin/chin-jaw-drop", chin="chin/chin-prominent", bones="cheek/cheek-bones", cheek="cheek/cheek-volume", eyes="eyes/eye-scale", slant="eyes/eye-corner2", bag="eyes/eye-bag", lids="eyes/eye-height2", hump="nose/nose-hump", nose="nose/nose-scale-horiz", nlong="nose/nose-scale-vert", tip="nose/nose-point", nwide="nose/nose-width1", vol="nose/nose-volume",
             mouth="mouth/mouth-scale-horiz", corners="mouth/mouth-angles", lip="mouth/mouth-lowerlip-volume", ulip="mouth/mouth-upperlip-volume", brow="eyebrows/eyebrows-angle", browy="eyebrows/eyebrows-trans", temple="forehead/forehead-temple", high="forehead/forehead-scale-vert", ears="ears/ear-wing", earbig="ears/ear-scale", fat="head/head-fat", age="head/head-age",
             oval="head/head-oval", round="head/head-round", square="head/head-square", rect="head/head-rectangular", tri="head/head-triangular", itri="head/head-invertedtriangular", diamond="head/head-diamond", long="head/head-scale-vert", double="neck/neck-double")
    return {T[a]: -b if a == "brow" else b for a, b in k.items()}      # brow > 0 frowns, < 0 worries


# named in the novel
head("bayern", "man", "man_mid", "crop", "brown", F_(square=.5, jaw=.25, chin=.2, bones=.1, hump=.2, nwide=.15, brow=-.05, corners=.1), beard="boxed", brow="thick", iris="#5a4a32", names=["Sir Bayern", "Corps foreman"])
head("ulrich", "man", "man_young", "sidepart", "sand", F_(oval=.4, jaw=-.2, chin=-.4, drop=-.15, nose=-.1, tip=.2, eyes=.1, corners=-.25, brow=-.3), iris="#6b6f58")
head("neumann", "man", "man_mid", "swept", "dark", F_(rect=.4, jaw=.15, chin=.25, bones=.4, cheek=-.3, hump=.45, nlong=.15, slant=.2, eyes=-.1, corners=-.35, brow=.35), beard="goatee", brow="thick", iris="#4b4238", grey=.12)
head("curno", "man", "man_mid", "crop", "ash", F_(rect=.3, square=.2, chin=.2, bones=.2, hump=.3, bag=.3, corners=-.1), beard="moustache", brow="bushy", grey=.45, iris="#54606a")
head("shylo", "man", "man_mid", "receding", "black", F_(tri=.35, itri=.25, jaw=-.55, chin=.45, bones=.65, cheek=-1., hump=.35, nlong=.35, nose=-.3, slant=.1, eyes=-.05, bag=.4, corners=-.25, temple=-.6, long=.35), tone="#f2ecea", red=.72, brow="thin", iris="#4a4640")
head("mitrosh", "stout", "man_mid", "receding", "brown", F_(round=.7, fat=.8, cheek=.9, double=.8, eyes=-.35, nose=.35, vol=.35, lip=.3, mouth=-.1, corners=.15), brow="thin", iris="#43382a", shadow=.4)
head("lacona", "man", "man_mid", "tied", "auburn", F_(oval=.4, bones=.35, cheek=-.2, hump=.2, nose=-.15, slant=.25, corners=.2, brow=.25, chin=.2), beard="goatee", brow="arched", iris="#5d6b4a")
head("ruperlan", "man", "man_mid", "long_man", "black", F_(diamond=.5, bones=.5, cheek=-.7, nlong=.25, nose=-.2, hump=.2, slant=.3, bag=.3, corners=-.15, brow=.3), tone="#eee9ea", red=.65, brow="arched", iris="#7b7f86")
head("tordes", "man", "man_young", "sidepart", "blond", F_(oval=.5, jaw=-.1, bones=.3, nose=-.2, slant=.2, corners=.35, eyes=.05, tip=.1), iris="#58707c")
head("publican", "oldman", "man_mid", "bald", "brown", F_(oval=.3, chin=-.35, jaw=-.15, bag=.45, slant=-.35, brow=-.7, corners=-.15, ears=.35, cheek=-.2), shadow=.6, brow="soft", iris="#5f5038", red=.92)
head("mother", "oldwoman", "woman_old", "grey_bun", "white", F_(oval=.3, cheek=-.45, bag=.5, slant=-.35, corners=.05, nose=.05), tone="#f6efec", red=.75, brow="thin", iris="#6a7076")
head("maid", "woman", "woman_young", "braid", "brown", F_(round=.30, cheek=.15, eyes=.25, nlong=-.15, tip=.15, mouth=-.05, corners=.10, lip=.15, ulip=.15), iris="#5b4a2a")
head("smith", "man", "man_mid", "crop", "black", F_(square=.6, jaw=.35, fat=.2, nwide=.4, nose=.2, hump=.2, brow=.1), beard="full", brow="bushy", iris="#3f3226")
head("clerk", "man", "man_mid", "sidepart", "grey", F_(long=.25, rect=.3, jaw=-.2, bones=.2, nlong=.25, nose=-.2, bag=.3, corners=-.15), beard="moustache", brow="thin", iris="#5a6468")
# The book's orcs are pig-headed, tusked and all muscle; it never names a colour. Ours are moss-grey, snouted and leaf-eared.
O = dict(tone="#b3b88c", red=.14, lips="#8f9c78", shapes=FACE7, head=1.06, tusk=True, snout=1.)
PIG = dict(tip=1., nwide=1., vol=.6, nose=1., ears=.7, earbig=1., high=-.45, temple=.4, browy=-.5, bones=.4)
head("arosh", "orc", "man_mid", "tied", "black", F_(square=.8, jaw=.7, drop=.4, chin=.35, eyes=-.30, mouth=.6, lip=.5, corners=.15, brow=.2, **PIG), brow="bushy", iris="#c08a2a", **O)
head("akush", "orc", "man_old", "long_man", "ash", F_(square=.9, jaw=.9, drop=.5, chin=.3, hump=.3, lids=-.6, bag=.5, eyes=-.35, mouth=.7, lip=.6, corners=-.2, brow=.15, fat=.3, **PIG), beard="full", brow="bushy", iris="#1f7a42", **{**O, "tusk": 1.3, "snout": 1.15, "tone": "#a3a684"})
head("orc", "orc", "man_mid", "crop", "dark", F_(square=.6, jaw=.6, drop=.3, chin=.25, eyes=-.25, mouth=.5, lip=.4, **PIG), brow="thick", iris="#a5832f", **{**O, "tone": "#b4b27e"})
# the people of the barony
C = dict(shapes=("Blink", "Open", "Smile", "BrowUp", "BrowDown"), budget=.34)
head("m1", "man", "man_young", "tousled", "brown", F_(oval=.2, nwide=.1, ears=.2, corners=.1), shadow=.3, iris="#5c4a30", **C)
head("m2", "man", "man_mid", "shaggy", "dark", F_(rect=.3, hump=.4, bones=.2, cheek=-.2), beard="full", iris="#4a3a28", **C)
head("m3", "man", "man_dark", "curly", "black", F_(oval=.3, nwide=.3, lip=.3, bones=.2), shadow=.2, iris="#2f2118", **C)
head("m4", "man", "man_young", "crop", "red", F_(round=.3, nose=.15, tip=.2, ears=.4, jaw=-.1), beard="boxed", iris="#5f6f6a", tone="#fff3ee", red=1.1, **C)
head("m5", "man", "man_mid", "receding", "ash", F_(square=.3, bag=.4, nose=.2, fat=.2, corners=-.15), shadow=.6, grey=.3, iris="#56503f", **C)
head("s1", "stout", "man_mid", "sidepart", "auburn", F_(round=.4, fat=.4, nose=.2, corners=.25), beard="full", iris="#4f4530", **C)
head("e1", "oldman", "man_old", "ring", "white", F_(oval=.2, nose=.25, earbig=.3, bag=.4), beard="long_beard", brow="bushy", iris="#66716f", **C)
head("e2", "oldman", "man_old", "receding", "grey", F_(rect=.3, hump=.3, cheek=-.4, earbig=.3), beard="full", brow="bushy", iris="#5a5040", **C)
head("w1", "woman", "woman_mid", "updo", "red", F_(square=.15, bones=.2, nose=.1, corners=.05), iris="#5d6a4a", **C)
head("w2", "woman", "woman_young", "braid", "blond", F_(oval=.4, eyes=.15, nose=-.15, tip=.1), iris="#5f7a8a", **C)
head("w3", "woman", "woman_mid", "bob", "dark", F_(rect=.2, hump=.25, bones=.3, corners=-.1), iris="#453322", **C)
head("w4", "woman", "woman_dark", "updo", "black", F_(oval=.3, lip=.35, ulip=.25, nwide=.25, bones=.3), iris="#2d1f17", **C)
head("g1", "oldwoman", "woman_old", "grey_bun", "grey", F_(round=.3, nose=.2, cheek=.1, bag=.3, corners=.15), iris="#5b5a4a", **C)
head("k1", "child", "man_young", "kid_messy", "brown", F_(round=.2, ears=.35, tip=.2), iris="#5a4630", tone="#fff4ee", **C)
head("k2", "child", "woman_young", "kid_pigtails", "red", F_(round=.3, eyes=.1, tip=.25), iris="#5f7464", tone="#fff4ee", **C)
# Lloyd's neighbours who ask for warm floors
head("otto", "stout", "man_young", "crop", "sand", F_(round=.5, fat=.55, cheek=.35, nose=.30, tip=.35, nwide=.2, ears=.35, eyes=-.10, corners=.45, chin=-.15), beard="moustache", brow="soft", iris="#4f6a7a", tone="#fff1ea", red=1.18, grey=.0, shapes=("Blink", "Open", "Smile", "BrowUp", "BrowDown"), budget=.5)
head("ivy", "woman", "woman_young", "chignon", "auburn", F_(oval=.45, round=.10, eyes=.22, nlong=-.10, nose=-.10, tip=.12, bag=.35, bones=.2, lip=.10, corners=.12), brow="soft", iris="#4e6a4c", tone="#fff5ef", shapes=("Blink", "Open", "Smile", "BrowUp", "BrowDown", "BrowSad"), budget=.5)

SWORD = [["Scabbard", "hips", [.225, -.02, -.005], [24, 0, 5]], ["Sword", "hips", [.225, .077, .038], [114, 0, 5]]]
who("maid", "woman_maid", "maid", height=1.62, rest="warm", names=["Maid", "Servant"], motions=dict(Idle="IdleFolded", Walk="WalkF"))
who("publican", "oldman_tradesman", "publican", height=1.70, rest="worried", names=["Publican"], motions=dict(Idle="IdleFolded", Walk="Walk"))
who("mother", "oldwoman_goodwife", "mother", height=1.54, rest="kind", names=["Publican’s mother"], motions=dict(Idle="IdleFolded", Walk="WalkOld"))
who("foreman", "man_knight", "bayern", height=1.82, rest="earnest", names=["Sir Bayern", "Corps foreman"], motions=dict(Idle="IdleHilt"), gear=SWORD)
who("ulrich", "man_knight", "ulrich", height=1.76, rest="proud", names=["Sir Ulrich"], dye=dict(tabard="#4d5a44"), motions=dict(Idle="Idle_2"), gear=SWORD)
who("newman", "man_knight", "neumann", height=1.86, rest="stern", names=["Sir Neumann", "Sir Newman", "Newman"], dye=dict(tabard="#6a2a2e"), motions=dict(Idle="IdleHilt", Walk="WalkProud"), gear=SWORD)
who("curno", "man_knight", "curno", height=1.80, rest="stern", names=["Sir Curno"], dye=dict(tabard="#4b3556"), motions=dict(Idle="IdleCrossed"), gear=SWORD)
who("lender", "man_lender", "shylo", height=1.84, rest="sly", names=["Creditor", "Shylo"], motions=dict(Idle="IdleBehind"))
who("shylo", "man_lender", "shylo", height=1.84, rest="sly", names=["Shylo"], motions=dict(Idle="IdleBehind"))
who("mitrosh", "stout_merchant", "mitrosh", height=1.68, rest="smug", names=["Mitrosh"], motions=dict(Idle="Idle_2"))
who("lacona", "man_lacona", "lacona", height=1.80, rest="proud", names=["Viscount Lacona"], motions=dict(Idle="Idle_2", Walk="WalkProud"))
who("ruperlan", "man_ruperlan", "ruperlan", height=1.82, rest="weary", names=["Ruperlan"])
who("tordes", "man_lender", "tordes", height=1.77, rest="jolly", names=["Tordes"], dye=dict(coat="#5a4a36", waistcoat="#7a5a2c"), motions=dict(Idle="IdleFolded"))
who("administrator", "man_lender", "clerk", height=1.74, rest="proud", names=["Administrator", "Physician"], dye=dict(coat="#3f4a4c"), motions=dict(Idle="IdleBehind"))
who("smith", "man_tradesman", "smith", height=1.80, rest="calm", names=["Blacksmith"], motions=dict(Idle="IdleCrossed"))
who("soldier", "man_guard", "m4", height=1.78, rest="earnest", names=["Soldier"], motions=dict(Idle="IdleHilt"), gear=SWORD)
who("arosh", "orc_orc", "arosh", height=2.12, rest="proud", names=["Arosh", "Arash"], motions=dict(Idle="IdleBrute"))
who("akush", "orc_orc", "akush", height=2.28, rest="brute", names=["Chief Akush", "Chief"], motions=dict(Idle="IdleCrossed"))
who("orc", "orc_orc", "orc", height=2.06, rest="brute", names=["Orc"], motions=dict(Idle="IdleBrute"))
who("otto", "stout_baker", "otto", height=1.70, rest="jolly", names=["Otto"], motions=dict(Idle="Idle_2"))
who("ivy", "woman_maid", "ivy", height=1.65, rest="kind", names=["Ivy"], dye=dict(dress="#6d5a3a", chemise="#c2b8a4", apron="#7f8a78", cord="#3f5a4a"), motions=dict(Idle="IdleFolded", Walk="WalkF"))
who("shepherd", "child_child", "k1", height=1.32, rest="earnest", names=["Shepherd boy", "Child"])
who("villager", "woman_goodwife", "w1", height=1.63, rest="warm", names=["Villager"], motions=dict(Idle="IdleFolded", Walk="WalkF"))
who("worker", "man_labourer", "m1", height=1.75, rest="weary", names=["Worker", "Woodcutter"], motions=dict(Idle="Idle_2"))
who("craftsman", "man_tradesman", "m3", height=1.74, rest="calm", names=["Craftsman"], motions=dict(Idle="IdleCrossed"))
who("sister", "woman_sister", "w2", height=1.65, rest="kind", names=["Sister Amabel"], motions=dict(Idle="IdleFolded", Walk="WalkF"))


def spec(id):
    s = dict(CAST[id]); like = s.pop("like", None)
    if like: b = spec(like); face = {**b.get("face", {}), **s.pop("face", {})}; b.update(s); b["face"] = face; s = b
    return s


def sealed(frame, face, head_=1., shapes=FACE7):
    """A person of this frame with their own face; from the neck down every vertex stays the frame's, so any head sits on any body."""
    from person import Person, N, INDEX
    from rig import weights
    f = FRAMES[frame]; bare = Person(f["macro"], f["torso"], ("Blink",), height=f["height"])
    if face is None: return bare
    p = Person(f["macro"], {**f["torso"], **face}, shapes, height=f["height"], head=head_); h = weights()[:, INDEX["head"]].copy(); q, g = p.q, p.g
    for k in ("eye", "teeth", "tongue", "eyelash"): h[np.unique(q[np.char.find(g.astype(str), k) >= 0])] = 1
    u = np.clip(h / .30, 0, 1); u = (u * u * (3 - 2 * u))[:, None]; wn = weights()[:13380]; ring = np.argsort(-(wn[:, INDEX["neck"]] - 4 * wn[:, INDEX["head"]]))[:80]; shift = bare.v[ring].mean(0) - p.v[ring].mean(0)
    p.v = bare.v * (1 - u) + (p.v + shift) * u; p.sd = {s: d * u for s, d in p.sd.items()}; p.J = np.where((np.arange(len(p.J)) >= 0)[:, None], bare.J, p.J); from person import vnormals; p.n = vnormals(p.v, q[g == "body"]); return p


def snout(p, k=1.):
    """Turns a wide human nose into a boar's: pushed out, cut off flat, with the nostrils looking forward; and the ears into leaves."""
    from person import N, vnormals
    v = p.v[:13380]; face = (np.abs(v[:, 0]) < .012) & (v[:, 1] > p.J[4][1] + .06); tip = v[face][np.argmax(v[face][:, 2])].copy()
    m = np.exp(-(((v[:, 0] - tip[0]) / .036) ** 2 + ((v[:, 1] - tip[1] + .022) / .034) ** 2) ** 1.5) * np.clip((v[:, 2] - tip[2] + .085) / .05, 0, 1); muz = np.array([0, -.002, .020]) * k; v += m[:, None] * muz; tip = tip + muz; p.muzzle = lambda q: np.exp(-(((q[:, 0] - tip[0]) / .036) ** 2 + ((q[:, 1] - tip[1] + .024) / .034) ** 2) ** 1.5)[:, None] * muz      # the whole muzzle comes forward, teeth and all
    for part in ("teeth", "tongue"): ids = np.unique(p.q[np.char.find(p.g.astype(str), part) >= 0]); p.v[ids] += p.muzzle(p.v[ids]) if len(ids) else 0
    n = np.array([0, .24, 1.]); n /= np.linalg.norm(n); up = np.array([0, 1., 0]) - n * n[1]; up /= np.linalg.norm(up); c = tip - n * .030 - up * .001; d = v - c                      # the nose laid out as a disc seen from the front
    px, py, h = d[:, 0] / 1.28, d @ up, d @ n; deep = vnormals(p.v, p.q[p.g == "body"])[:13380] @ n < -.25; rho = np.hypot(px, py * np.where(py < 0, 1.22, .92)); on = (h > -.016) & (rho < .060); st = lambda x, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1))
    R = np.interp(rho, [0, .007, .015, .021, .028, .040, .060], [0, .0110, .0205, .0250, .0285, .040, .060]) / np.maximum(rho, 1e-6); L = .030 + .013 * k; w = (1 - st(rho, .026, .048)) * on
    H_ = L * (1 - .04 * (rho / .02) ** 2) * (1 - st(rho, .0165, .036)) + h * st(rho, .0165, .036); X, U = px * R, py * R
    H_ += .0026 * np.exp(-((np.hypot(X, U) - .0215) / .0038) ** 2); hole = np.exp(-(((np.abs(X) - .0088) / .0052) ** 2 + ((U + .001 - .10 * np.abs(X)) / .0078) ** 2) ** 2); H_ -= .0125 * hole + .010 * deep * (rho < .024)                 # a raised rim, two round nostrils that look forward
    new = c + np.outer(X * 1.28, [1., 0, 0]) + np.outer(U, up) + np.outer(H_, n); v = v + (new - v) * w[:, None]; p.dark = np.zeros(len(p.v)); p.dark[:13380] = hole * w
    for sg in (1, -1):                                                                                                                                     # leaf ears: the upper outer edge drawn out to a point
        e = v[(v[:, 0] * sg > .066) & (v[:, 1] > tip[1] - .03) & (v[:, 1] < tip[1] + .07) & (v[:, 2] < tip[2] - .07)]
        if not len(e): continue
        c = e[np.argmax(e[:, 1] + .8 * e[:, 0] * sg)]; m = np.exp(-(np.linalg.norm((v - c) * [1, 1, .8], axis=1) / .020) ** 2) * (v[:, 0] * sg > .058); v += m[:, None] * np.array([sg * .026, .022, -.006]) * k
    p.v[:13380] = v; p.n = vnormals(p.v, p.q[p.g == "body"])


def tusks(p, size=1.):
    """Two lower fangs that push past the lips and drop with the jaw."""
    from parts import teeth
    ids, _, _ = teeth(p.v, "lower"); P = p.v[ids]; out = []; k = np.ptp(P[:, 0]); lip = p.v[:13380][(np.abs(p.v[:13380, 0]) < .03) & (np.abs(p.v[:13380, 1] - P[:, 1].max()) < .03)][:, 2].max()
    top = P[:, 1].max(); body = p.v[:13380]
    for sg in (1, -1):
        x = P[:, 0].mean() + sg * k * .40; j = int(np.argmin(np.abs(P[:, 0] - x))); t = np.linspace(0, 1, 9); near = body[(np.hypot(body[:, 0] - x, body[:, 1] - top) < .010) & (body[:, 2] > 0)]; z = near[:, 2].max(); L = .058 * size
        path = np.stack([x + sg * (.004 * t + .020 * t ** 2), top - .006 + L * t ** 1.15, z - .012 + .017 * np.sin(np.clip(t * 3.2, 0, 1) * np.pi / 2) + .010 * t], 1); r = .0092 * size * (1 - t ** 1.9) + .0004; s_ = 10; th = np.linspace(0, 2 * np.pi, s_ + 1); d = np.stack([np.cos(th), 0 * th, np.sin(th)], 1)
        V = (path[:, None] + r[:, None, None] * d[None]).reshape(-1, 3); n = np.tile(d, (9, 1)); i = np.arange(9 * (s_ + 1)).reshape(9, s_ + 1); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); W = np.zeros((len(V), len(p.J))); W[:, p.INDEX_head] = 1
        out.append(dict(mat="Tusk", pos=V, nrm=n, uv=np.zeros((len(V), 2)), tri=tri, W=W, morph={s: np.tile(m[ids[j]], (len(V), 1)) for s, m in p.sd.items()}))
    return out


def headfaces():
    from rig import weights, INDEX
    return weights()[:, INDEX["head"]] > .002


def build_body(id, out=OUT):
    from person import N, INDEX
    t0 = time.time(); s = dict(BODIES[id]); p = sealed(s["frame"], None); p.male = FRAMES[s["frame"]]["macro"]["gender"] > .5; o = dressed(p, s["outfit"], out, palette=s.get("palette"), tag=id, detail=s.get("cloth", 1.))
    mine = np.zeros(N, bool); mine[np.unique(p.q[~headfaces()[p.q].any(1)])] = True; keep = ~o["hide"][:N] & mine
    col = np.ones((N, 4)); col[:, 1:] = 0; col[:, 0] = p.occ([(q["pos"], q["tri"], .92) for q in o["prims"]]); p.sd = {}; p.shapes = ()
    p.skin(keep, col, only=~headfaces()[p.q].any(1))
    for m in list(p.meshes): p.meshes["Body"] = p.meshes.pop(m)
    for q in o["prims"]: p.add("Clothes", q)
    for sd in "LR": p.J[INDEX[f"eye_{sd}"]] = p.v[np.unique(p.q[p.g == f"helper-{sd.lower()}-eye"])].mean(0)
    tris = p.save(f"{out}/{id}.glb", id); print(f"{id:22s} {tris:6d} tris {os.path.getsize(f'{out}/{id}.glb') / 1024:6.0f} KB  {time.time() - t0:4.0f} s", flush=True)
    return id, dict(part="body", frame=s["frame"], height=FRAMES[s["frame"]]["height"], headgear=o["headgear"] or "", **({"brim": o["brim"]} if o.get("brim") and o["headgear"] == "hat" else {}), regions=o["regions"], Cloth=dict(o["params"]))


def build_head(id, out=OUT):
    from person import N, INDEX
    from hair import hair, brows, lashes, beard, scalp_mask, beard_mask
    t0 = time.time(); s = dict(HEADS[id]); p = sealed(s["frame"], s["face"], s.get("head", 1.03), tuple(s.get("shapes", FACE7))); p.male = FRAMES[s["frame"]]["macro"]["gender"] > .5; bald = s["hair"] == "bald"
    if s.get("snout"): snout(p, s["snout"])
    mane = _list(hair(p, s["hair"], seed=s.get("seed", 1), budget=s.get("budget", .45))) if not bald else []
    col = np.ones((N, 4)); col[:, 1] = 0 if bald else scalp_mask(p, s["hair"]); col[:, 2] = beard_mask(p, s["beard"]) if s.get("beard") else beard_mask(p, "full") * s.get("shadow", 0.) if p.male else 0; col[:, 3] = 0
    col[:, 0] = p.occ([(q["pos"], q["tri"], .55) for q in mane]) * (1 - .9 * getattr(p, "dark", np.zeros(len(p.v)))[:N]); p.skin(np.arange(N) < 13380, col, only=headfaces()[p.q].any(1))
    for q in p.meshes.pop("Body", []): q.pop("morph", None); p.add("Scalp", q)
    p.eyes(); p.mouth(); eye = p.J[[INDEX["eye_L"], INDEX["eye_R"]]].mean(0)
    for q in mane: q["uv2"] = np.stack([q["pos"][:, 1] - eye[1], q["pos"][:, 2] - eye[2]], 1); p.add("Hair", q)
    if s.get("beard"): [p.add("Beard", q) for q in _list(beard(p, s["beard"]))]
    [p.add("Face", q) for q in _list(brows(p, s.get("brow", "soft")))]
    if s.get("tusk"): p.INDEX_head = INDEX["head"]; [p.add("Face", q) for q in tusks(p, s["tusk"] if s["tusk"] is not True else 1.)]
    if s.get("lash", "soft") != "none": [p.add("Face", q) for q in _list(lashes(p, s.get("lash", "short" if p.male else "soft")))]
    tris = p.save(f"{out}/{id}.glb", id); print(f"{id:22s} {tris:6d} tris {os.path.getsize(f'{out}/{id}.glb') / 1024:6.0f} KB  {time.time() - t0:4.0f} s", flush=True)
    return id, dict(part="head", frame=s["frame"], tusk=bool(s.get("tusk")), **looks(dict(s, man=p.male), bald))


def looks(s, bald):
    h = HAIR[s.get("colour", "brown")]; b = HAIR[s.get("beard_colour", s.get("colour", "brown"))]; dark = lambda c, k: "#" + "".join(f"{min(255, int(int(c[i:i + 2], 16) * k)):02x}" for i in (1, 3, 5))
    return dict(Skin=dict(skin=s["skin"], tone=s.get("tone", "#ffffff"), redness=s.get("red", 1.), scalp=h[0], scalp_mix=0. if bald else .85, stubble=b[0], stubble_mix=.6 if s.get("beard") else .35 * bool(s.get("shadow")), lips=s.get("lips", "#ffffff")),
                Eye=dict(iris=s.get("iris", "#4a3420")), Hair=dict(colour=h[0], tips=h[1], grey=s.get("grey", 0.), shine=s.get("shine", 1.)), Beard=dict(colour=b[0], tips=b[1], grey=s.get("grey", 0.)), Brow=dict(colour=dark(b[0], s.get("brow_dark", .85)), tips=b[0], thin=.78 if s.get("man", True) else .55))


# Who only turns up in later chapters: exported as a pack of their own (tools/export_web.sh), so the title comes up sooner.
LATER = {"body_" + b for b in ("man_guard", "man_knight", "man_lender", "man_ruperlan", "man_lacona", "stout_merchant", "oldman_elder", "woman_sister", "orc_orc", "stout_tradesman", "oldman_tradesman", "oldwoman_goodwife", "woman_worker_f", "child_child", "stout_baker")} | \
        {"head_" + h for h in ("bayern", "ulrich", "neumann", "curno", "shylo", "mitrosh", "lacona", "ruperlan", "tordes", "clerk", "smith", "arosh", "akush", "orc", "m2", "m4", "e1", "e2", "w4", "k2", "m3", "m5", "w3", "g1", "s1", "k1", "publican", "mother", "otto", "ivy")}


def build(id, out=OUT):
    if id in LATER: out = out + "/later"; os.makedirs(out, exist_ok=True)
    if id in BODIES: return build_body(id, out)
    if id in HEADS: return build_head(id, out)
    if "parts" in CAST.get(id, {}): return id, dict(CAST[id])
    id, _, over = id.partition(":")
    from person import Person, N, INDEX, NAMES
    from hair import hair, brows, lashes, beard, scalp_mask, beard_mask
    t0 = time.time(); s = spec(id); s.update(json.loads(over or "{}")); name = s.pop("as", id); crowd = s.get("crowd", False)
    shapes = s.get("shapes") or (("Blink", "Open", "Smile", "BrowUp", "BrowDown") if crowd else None)
    p = Person(s["macro"], s.get("face"), *((shapes,) if shapes else ()), height=s["height"], head=s.get("head", 1.03)); p.male = s["macro"].get("gender", 1) > .5
    detail = .45 if crowd else 1.
    o = dressed(p, s["outfit"], out, palette=s.get("palette"), tag=name, detail=s.get("cloth", 1.)); hood = o["headgear"]
    col = np.ones((N, 4)); col[:, 3] = 0
    style = s.get("hair"); bald = style in (None, "bald")
    if not bald: col[:, 1] = scalp_mask(p, style)
    else: col[:, 1] = 0
    if s.get("beard"): col[:, 2] = beard_mask(p, s["beard"])
    elif p.male and s.get("shadow"): col[:, 2] = beard_mask(p, "full") * s["shadow"]
    else: col[:, 2] = 0
    mane = _list(hair(p, style, seed=s.get("seed", 1), budget=s.get("budget", detail))) if not bald and s.get("hair_mesh", True) else []
    col[:, 0] = p.occ([(q["pos"], q["tri"], .55) for q in mane] + [(q["pos"], q["tri"], .92) for q in o["prims"]])
    for q in mane: p.add("Hair", q)
    col[:, 3] = p.lipmask() if hasattr(p, "lipmask") else 0
    keep = ~o["hide"][:N]; nk = p.J[INDEX["neck"]]; keep |= s.get("open", .02) is not None and (np.abs(p.v[:, 0]) < .088) & (p.v[:, 1] > nk[1] - (s.get("open", .02) or 0)) & (p.v[:, 2] > nk[2] - .02) & (np.arange(N) < 13380)      # no torn skin edge inside a loose collar
    if s.get("arms"):                                                                  # in first person one looks down his cuffs, so there the wrists go on inside
        W = p.W[:, [INDEX[n] for n in NAMES if n.startswith("forearm")]].max(1); far = np.min([np.linalg.norm(p.v - p.J[INDEX[f"hand_{x}"]], axis=1) for x in "LR"], 0); old, p.meshes = p.meshes, {}; p.skin(keep | ((W > .2) & (far < .13)), col); p.bare = p.meshes.get("Body", []); p.meshes = old
    p.skin(keep, col); p.eyes(); p.mouth()
    if s.get("beard"):
        for q in _list(beard(p, s["beard"])): p.add("Beard", q)
    for q in _list(brows(p, s.get("brow", "soft"))): p.add("Face", q)
    if s.get("lash", "soft") != "none":
        for q in _list(lashes(p, s.get("lash", "soft"))): p.add("Face", q)
    for q in o["prims"]: p.add("Clothes", q)
    tris = p.save(f"{out}/{name}.glb", name)
    if s.get("arms"): arms(p, f"{out}/{name}_arms.glb", name)
    e = dict({k: s[k] for k in ("names", "motions", "crowd", "gear", "rest") if k in s}, height=s["height"], male=bool(p.male), Cloth=dict(o["params"]), **looks(dict(s, man=p.male), bald))
    print(f"{name:14s} {tris:6d} tris {os.path.getsize(f'{out}/{name}.glb') / 1024:6.0f} KB  cloth {os.path.getsize(f'{out}/{name}_cloth.webp') / 1024:4.0f} KB  {time.time() - t0:4.0f} s", flush=True)
    return name, e


def arms(p, path, name):
    """His own arms and sleeves without the rest of him, for the first-person view."""
    from rig import INDEX, NAMES
    keep = [INDEX[n] for n in NAMES if n.startswith(("upper_arm", "forearm", "hand", "thumb", "index", "middle", "ring", "pinky"))]; old = p.meshes; p.meshes = {}
    for m in ("Body", "Clothes"):
        for q in (p.bare if m == "Body" else old.get(m, [])):
            w = q["W"][:, keep].sum(1); on = w > (.97 if m == "Body" else .30); t = q["tri"][on[q["tri"]].all(1)]
            if not len(t): continue
            W = np.zeros_like(q["W"]); W[:, keep] = q["W"][:, keep] / np.maximum(w, 1e-3)[:, None]; q = dict(q, W=W)       # the shoulder of the sleeve goes with the arm
            ids, inv = np.unique(t, return_inverse=True); r = {k: (v[ids] if isinstance(v, np.ndarray) and len(v) == len(q["pos"]) and k != "tri" else v) for k, v in q.items() if not k.startswith("morph")}; r["tri"] = inv.reshape(-1, 3); p.add(m, r)
    p.save(path, name + "_arms"); p.meshes = old


def dressed(p, name, out, **k):
    """garments.outfit(), remembered between runs while the body and the recipe stay the same."""
    import glob, hashlib, pickle, shutil
    from garments import outfit
    here = os.path.dirname(os.path.abspath(__file__)); h = hashlib.sha1(np.round(p.v[p.v[:, 1] < p.J[4][1] - .02], 4).tobytes() + repr((name, sorted(k.items(), key=str))).encode())
    for f in sorted(glob.glob(f"{here}/garments*.py")) + [f"{here}/fabrics.py"]: h.update(open(f, "rb").read())
    d = os.environ.get("PEOPLE_CACHE", "/tmp/people_cache"); os.makedirs(d, exist_ok=True); fn = f"{d}/{h.hexdigest()[:16]}"
    if os.path.exists(fn + ".pkl") and os.path.exists(fn + ".webp"):
        o = pickle.load(open(fn + ".pkl", "rb"))
        if "regions" in o: shutil.copy(fn + ".webp", f"{out}/{k['tag']}_cloth.webp"); return o
    o = outfit(p, name, out, **k); b = o.pop("bench"); o["regions"] = [n for n, _ in sorted(b.regions.items(), key=lambda x: x[1][0])]; shutil.copy(f"{out}/{k['tag']}_cloth.webp", fn + ".webp"); pickle.dump(o, open(fn + ".pkl", "wb")); return o


def _list(x): return x if isinstance(x, (list, tuple)) else [x]


def clean(v):
    if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)): return [clean(x) for x in v]
    if isinstance(v, (float, np.floating)): return round(float(v), 4)
    if isinstance(v, np.integer): return int(v)
    return v


if __name__ == "__main__":
    if sys.argv[1:] == ["--looks"]:                                        # colours only: nothing is built again
        path = f"{OUT}/cast.json"; old = json.load(open(path))
        for k in old:
            if k in HEADS: h = HEADS[k]; old[k].update(clean(looks(dict(h, man=FRAMES[h["frame"]]["macro"]["gender"] > .5), h["hair"] == "bald")))
            elif k in CAST and "parts" in CAST[k]: old[k] = clean(CAST[k])
            elif k in CAST: h = spec(k); old[k].update(clean({**looks(dict(h, man=h["macro"]["gender"] > .5), h.get("hair") in (None, "bald")), **{q: h[q] for q in ("motions", "rest", "gear") if h.get(q)}}))
        json.dump(old, open(path, "w"), indent=1); sys.exit()
    ids = sys.argv[1:] or list(BODIES) + list(HEADS) + list(CAST); path = f"{OUT}/cast.json"
    import fcntl, traceback
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(min(len(ids), int(os.environ.get("JOBS", max(1, (os.cpu_count() or 2) - 1))))) as ex:
        for f in as_completed([ex.submit(build, i) for i in ids]):
            try: k, e = f.result()
            except Exception: traceback.print_exc(); continue
            with open(path + ".lock", "w") as l:                               # several runs may write at once
                fcntl.flock(l, fcntl.LOCK_EX); old = json.load(open(path)) if os.path.exists(path) else {}; old[k] = clean(e)
                for c, v in CAST.items():
                    if "parts" in v: old[c] = clean(v)
                order = list(CAST) + list(BODIES) + list(HEADS); old = {q: old[q] for q in sorted(old, key=lambda q: order.index(q) if q in order else 999) if q in order or q.startswith("try_")}; json.dump(old, open(path, "w"), indent=1)
    os.path.exists(path + ".lock") and os.remove(path + ".lock")
