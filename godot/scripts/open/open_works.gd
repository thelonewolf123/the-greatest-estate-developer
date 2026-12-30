class_name OpenWorks
extends RefCounted
## The engineering rules: what can be found out about each site, what can be
## drawn, and what a drawing will do. Pure functions over plain dictionaries,
## so tests and the drawing board share them.
##
## A design is {option id: choice index}. `facts` is {finding id: true}.
## analyse() is what Lloyd can work out from what he has found so far; hidden
## faults show up as "unknown" there. truth() is what actually happens.

const MATERIALS := {
	"stone": ["Stone", 2.0], "timber": ["Timber", 2.4], "lime": ["Lime", 3.0], "gravel": ["Gravel", 0.8], "clay": ["Clay", 0.5],
}

## Findings: things to walk up to and inspect. `at` is metres from the work's
## centre (see OpenSite.CENTRE). `lens` ones only show while surveying.
const FINDINGS := {
	"floor": {
		"void": {"title": "The loose board", "at": [1.0, 5.2], "text": "Hollow. A forearm deep down to clay. Whoever built this left me a crawlspace and no idea what it was for.", "note": "Room under the boards for channels, 40 cm deep."},
		"nest": {"title": "The hearth", "at": [-4.6, -5.8], "text": "Smoke rolls out instead of up. There are twigs in the soot. Something with feathers has bought the upper floor of this chimney.", "note": "A jackdaw's nest is blocking the chimney."},
		"joist": {"title": "The floor joist", "at": [-1.5, 3.0], "lens": true, "text": "My thumb goes in up to the nail. This joist isn't holding the floor up. It's just nearby.", "note": "One joist is rotten. It won't carry a heavy floor."},
		"damp": {"title": "The wet corner", "at": [6.4, 5.4], "lens": true, "text": "Water, coming up through the clay. Heat this without a dry bed and I've built a very large kettle.", "note": "Groundwater rises in the north corner."},
		"clay": {"title": "The ground", "at": [0.2, -1.2], "lens": true, "text": "Stiff blue clay. It'll hold a trench without boards and it'll seal a flue. Free, too, my favourite price.", "note": "Good clay below. Channels will hold their shape."},
	},
	"street": {
		"ruts": {"title": "The ruts", "at": [1.5, 12], "text": "A hand and a half deep. That's not a road, it's a mould for making carts.", "note": "Loaded carts sink 20 cm. The base has to carry four tonnes."},
		"gutters": {"title": "The roof edges", "at": [-5.2, 20], "text": "Every roof on this street empties onto it. Twenty roofs. No gutter. The street isn't under the rain, it's under the houses.", "note": "Twenty roofs drain into the street. It needs ditches."},
		"layers": {"title": "The old trial pit", "at": [-3.6, -6], "text": "Cobbles, mud, cobbles, mud, cobbles. Three streets, one on top of the other. Each of them thought the last one just needed more street.", "note": "Soft clay swallows bare paving. Three earlier streets are down there."},
		"spring": {"title": "The wet patch that never dries", "at": [3.2, 28], "lens": true, "text": "There's a spring under here. Pave over it and in a month I'll have a fountain, and not on purpose.", "note": "A spring rises under the south end. It needs a culvert."},
		"fall": {"title": "The fall of the ground", "at": [0, -18], "lens": true, "text": "It falls towards the square. Slightly. Just enough that everything that lands on the street ends up outside the bakery.", "note": "The ground falls north, so ditches should run south to the gate."},
	},
	"bridge": {
		"flood": {"title": "The old willow", "at": [31, 8], "text": "Straw in the branches, up above my head. Nobody throws straw that high for fun. That's where the river was.", "note": "Floods rise 2.6 m above today's water."},
		"piles": {"title": "What's left of the old bridge", "at": [24, -5], "text": "Oak stumps, snapped clean, all leaning downstream. It didn't rot. It was pushed.", "note": "The last bridge had seven thin piers. Driftwood dammed against them and took it down."},
		"bank": {"title": "The near bank", "at": [28, 0], "text": "Gravel and firm clay. You could stand a cathedral on this. I'd need a client first.", "note": "The banks will take a heavy abutment."},
		"silt": {"title": "The river bed", "at": [22, 3], "lens": true, "text": "Two metres of silt, then gravel, then rock. Anything stood on that silt will be in the lake by spring.", "note": "The bed is 2 m of silt over gravel. Footings must go through it."},
		"gnaw": {"title": "Tooth marks in the mortar", "at": [25, -8], "lens": true, "text": "Something has eaten the mortar out of these stones. Eaten. In rows. Like corn.", "note": "Something here eats lime mortar."},
	},
}

## What can be drawn. Each option: [title, [[choice, one line about it], ...]].
const OPTIONS := {
	"floor": {
		"spacing": ["Channels", [["Three wide channels", "Quick to dig. Warm stripes, cold stripes."], ["Four channels", "Even enough that nobody will write in."], ["Five close channels", "Warm wall to wall. More digging, more stone."]]],
		"slab": ["Stone over the channels", [["Thin slabs", "Hot in minutes, cold in minutes."], ["Medium slabs", "Holds its heat past closing time."], ["Thick slabs", "Warm till morning, and very, very heavy."]]],
		"firebox": ["Firebox", [["Small", "Sips fuel. Struggles to push smoke through five channels."], ["Large", "Eats fuel. Pulls like a horse."]]],
		"joists": ["Joists", [["Leave them", "They've stood this long."], ["Sister the weak one", "Bolt a sound timber beside it."], ["Replace the lot", "Costly, and nobody will ever see it."]]],
		"bed": ["Under the channels", [["Bare earth", "Free."], ["Gravel and clay bed", "Keeps ground water out of the flues."]]],
	},
	"street": {
		"width": ["Width", [["Four metres", "One cart, and an argument when they meet."], ["Six metres", "Two carts pass if both drivers are sober."], ["Eight metres", "Carts, stalls and a parade."]]],
		"base": ["Base", [["None", "Straight onto the clay, like the last three."], ["Gravel", "A hand deep, rammed."], ["Rubble and gravel", "Knee deep. The part nobody sees and everybody drives on."]]],
		"surface": ["Surface", [["Rammed gravel", "Cheap, dusty, needs raking every spring."], ["Cobbles", "Hard-wearing. Loud. Honest."], ["Dressed stone", "Smooth enough to skate on, which children will discover."]]],
		"drain": ["Drainage", [["None", "Rain will find its own way. It always has."], ["One ditch", "One side dry, one side jealous."], ["Crown and two ditches", "The middle sits proud and the water walks to the sides."]]],
		"culvert": ["The south end", [["Pave straight over", "What could be under there?"], ["Lay a culvert", "A stone pipe for whatever's under there."]]],
	},
	"bridge": {
		"piers": ["Piers in the water", [["Two", "Long spans, and little for a flood to push on."], ["Three", "A fair balance."], ["Five", "Short easy spans. Five places for driftwood to catch."]]],
		"build": ["Deck", [["Plain timber beams", "Good up to about 12 m a span."], ["Trussed timber", "Triangles. Good up to about 20 m a span."], ["Stone arches", "Good up to about 16 m, for ever, if the footings never move."]]],
		"footing": ["Footings", [["On the river bed", "Set them down and hope."], ["Driven piles", "Oak through the silt into gravel."], ["Down to the rock", "Slow, wet, expensive, permanent."]]],
		"height": ["Deck height", [["Low, 2 m over the water", "Least stone. A paddling pool in spring."], ["Middle, 3.5 m", "Clear of an ordinary flood."], ["High, 5 m", "Clear of a very bad one. Taller piers, more stone."]]],
		"width": ["Width", [["Two metres", "People, goats, a determined barrow."], ["Three metres", "One loaded cart."], ["Five metres", "Carts both ways."]]],
		"nose": ["Pier noses", [["Square", "Simple. Water piles up against them."], ["Pointed cutwaters", "Splits the current and sheds driftwood."]]],
	},
}

const DEFAULTS := {
	"floor": {"spacing": 1, "slab": 1, "firebox": 0, "joists": 0, "bed": 0},
	"street": {"width": 1, "base": 0, "surface": 1, "drain": 0, "culvert": 0},
	"bridge": {"piers": 1, "build": 0, "footing": 0, "height": 0, "width": 1, "nose": 0},
}
const TITLES := {"floor": "The Copper Stag: heated floor", "street": "Market Street", "bridge": "The Farside bridge"}
const SPAN := 58.0               ## metres between the bridge abutments
const PIERS := [2, 3, 5]
const FLOOD_RISE := 2.6
const DECK := [2.0, 3.5, 5.0]
const SOFT := ["fuel", "room", "traffic"]   ## matter for income, not for safety
const PASS := 55                 ## anything below this will fail or disappoint


static func choice(d: Dictionary, k: String) -> int:
	return int(d.get(k, 0))


## Materials a design needs, {material: units}.
static func materials(work: String, d: Dictionary) -> Dictionary:
	match work:
		"floor":
			var channels: int = [3, 4, 5][choice(d, "spacing")]
			var m := {"stone": channels + [2, 4, 8][choice(d, "slab")] + [1, 3][choice(d, "firebox")], "clay": channels, "timber": [0, 2, 6][choice(d, "joists")], "gravel": [0, 4][choice(d, "bed")], "lime": 1}
			return m
		"street":
			var w: float = [4.0, 6.0, 8.0][choice(d, "width")] / 6.0
			return {"gravel": roundi(w * ([4, 26, 34][choice(d, "base")] + [24, 6, 4][choice(d, "surface")])),
				"stone": roundi(w * ([0, 0, 18][choice(d, "base")] + [0, 22, 40][choice(d, "surface")])) + [0, 5, 10][choice(d, "drain")] + [0, 7][choice(d, "culvert")],
				"lime": roundi(w * [0, 0, 5][choice(d, "surface")]), "timber": 0, "clay": 0}
		_:
			var n: int = PIERS[choice(d, "piers")]
			var w: float = [0.75, 1.0, 1.5][choice(d, "width")]
			var h: float = [0.8, 1.0, 1.25][choice(d, "height")]
			var stone: float = n * 7.0 * w * h + 14.0 * h + [0.0, 0.0, 74.0 * w][choice(d, "build")] + [0.0, 0.0, n * 7.0][choice(d, "footing")] + [0.0, n * 1.5][choice(d, "nose")]
			var timber: float = [44.0 * w, 58.0 * w, 12.0][choice(d, "build")] + [0.0, n * 5.0, n * 2.0][choice(d, "footing")]
			return {"stone": roundi(stone), "timber": roundi(timber), "lime": roundi(stone * 0.12), "gravel": 10, "clay": 0}


static func material_cost(mats: Dictionary, price := {}) -> int:
	var total := 0.0
	for k in mats:
		total += float(mats[k]) * float(price.get(k, MATERIALS[k][1]))
	return ceili(total)


## Worker-hours to build it.
static func hours(work: String, d: Dictionary) -> float:
	match work:
		"floor":
			return 10.0 + [0, 3, 6][choice(d, "spacing")] + [0, 2, 5][choice(d, "slab")] + [0, 2, 7][choice(d, "joists")] + [0, 2][choice(d, "bed")]
		"street":
			return [0.8, 1.0, 1.25][choice(d, "width")] * (18.0 + [0, 16, 28][choice(d, "base")] + [4, 14, 24][choice(d, "surface")]) + [0, 6, 12][choice(d, "drain")] + [0, 7][choice(d, "culvert")]
		_:
			var n: int = PIERS[choice(d, "piers")]
			return [0.85, 1.0, 1.25][choice(d, "width")] * (34.0 + n * 8.0 + [0.0, 14.0, 62.0][choice(d, "build")]) + n * [0.0, 5.0, 13.0][choice(d, "footing")] + [0.0, 6.0, 15.0][choice(d, "height")] + [0.0, n * 2.0][choice(d, "nose")]


## Everything found: the real behaviour of a design.
static func truth(work: String, d: Dictionary) -> Dictionary:
	var all := {}
	for f in FINDINGS[work]:
		all[f] = true
	return analyse(work, d, all)


## What Lloyd can work out. Returns {measures: [[id, title, value or -1 when it
## rests on something not found out yet, remark]], score, cost, hours, days,
## warnings}. Values are 0..100.
static func analyse(work: String, d: Dictionary, facts: Dictionary, price := {}) -> Dictionary:
	var out: Array = []
	match work:
		"floor": out = _floor(d, facts)
		"street": out = _street(d, facts)
		_: out = _bridge(d, facts)
	var worst := 100
	var total := 0
	var known := 0
	for m in out:
		if int(m[2]) >= 0:
			if not m[0] in SOFT:
				worst = mini(worst, int(m[2]))
			total += int(m[2])
			known += 1
	var mats := materials(work, d)
	return {"measures": out, "worst": worst, "score": roundi(worst * .6 + (total / float(maxi(known, 1))) * .4), "materials": mats,
		"cost": material_cost(mats, price), "hours": hours(work, d), "complete": known == out.size()}


static func _m(id: String, title: String, v: float, remark: String) -> Array:
	return [id, title, clampi(roundi(v), 0, 100), remark]


static func _unknown(id: String, title: String, remark: String) -> Array:
	return [id, title, -1, remark]


static func _floor(d: Dictionary, facts: Dictionary) -> Array:
	var out := []
	var sp := choice(d, "spacing")
	var slab := choice(d, "slab")
	var fire := choice(d, "firebox")
	var warm: float = [56, 76, 90][sp] + [4, 8, 2][slab] + [0, 6][fire]
	if facts.has("damp"):
		if choice(d, "bed") == 0: warm -= 34
		out.append(_m("warmth", "Warmth", warm, "The wet corner is stealing the heat." if choice(d, "bed") == 0 else "Even in the north corner."))
	else:
		out.append(_m("warmth", "Warmth", warm, "If the ground is dry. Nobody has checked the corners."))
	var draw: float = 88 - [0, 6, 18][sp] + [0, 14][fire] - (0 if fire == 1 or sp < 2 else 26)
	if facts.has("nest"):
		draw -= 0.0 if facts.get("nest_cleared", false) else 48.0
		out.append(_m("draw", "Smoke goes up", draw, "" if facts.get("nest_cleared", false) else "Not with a jackdaw living in the chimney."))
	else:
		out.append(_unknown("draw", "Smoke goes up", "Look at the hearth first."))
	var load_v: float = 96 - [4, 16, 34][slab]
	if facts.has("joist"):
		load_v -= [[12, 40, 60], [0, 4, 14], [0, 0, 0]][choice(d, "joists")][slab]
		out.append(_m("strength", "Floor stays up", load_v, "The rotten joist won't take it." if load_v < PASS else ""))
	elif choice(d, "joists") == 2:
		out.append(_m("strength", "Floor stays up", load_v, "New joists settle the question."))
	else:
		out.append(_unknown("strength", "Floor stays up", "What is holding this floor up?"))
	var fuel: float = [88, 60][fire] - [0, 4, 10][sp] + [-6, 4, 8][slab]
	out.append(_m("fuel", "Fuel thrift", fuel, ""))
	return out


static func _street(d: Dictionary, facts: Dictionary) -> Array:
	var out := []
	var base := choice(d, "base")
	var surf := choice(d, "surface")
	var drain := choice(d, "drain")
	var bear: float = [22, 66, 94][base] + [0, 4, 2][surf]
	if facts.has("ruts") or facts.has("layers"):
		out.append(_m("bearing", "Carries carts", bear, "It will sink like the other three." if base == 0 else ""))
	else:
		out.append(_unknown("bearing", "Carries carts", "How deep do the carts go in? Look at the ruts."))
	var dry: float = [20, 62, 92][drain] + (4 if surf == 0 else 0) - (6 if choice(d, "width") == 2 and drain == 1 else 0)
	if facts.has("gutters"):
		out.append(_m("drainage", "Sheds water", dry, "Twenty roofs say otherwise." if drain == 0 else ""))
	else:
		out.append(_unknown("drainage", "Sheds water", "Where does the water come from? Look up."))
	var life: float = [48, 80, 92][surf] + [-34, 0, 6][base] + [-18, 0, 4][drain]
	if facts.has("spring"):
		if choice(d, "culvert") == 0: life -= 36
		out.append(_m("life", "Years of wear", life, "The spring will lift it within the year." if choice(d, "culvert") == 0 else "The spring has somewhere to go."))
	else:
		out.append(_m("life", "Years of wear", life, "If the ground is what it looks like."))
	var room: float = [46, 76, 96][choice(d, "width")]
	out.append(_m("room", "Room for trade", room, ""))
	return out


static func _bridge(d: Dictionary, facts: Dictionary) -> Array:
	var out := []
	var n: int = PIERS[choice(d, "piers")]
	var span := SPAN / float(n + 1)
	var allow: float = [12.0, 20.0, 16.0][choice(d, "build")]
	var strong: float = 92.0 * minf(1.0, pow(allow / span, 1.6)) + minf(8.0, maxf(0.0, (allow / span - 1.0) * 20.0)) - [0, 2, 6][choice(d, "width")]
	out.append(_m("strength", "Carries its load", strong, "%d spans of %.0f m%s" % [n + 1, span, ". Too long for this deck." if strong < PASS else "."]))
	if facts.has("flood"):
		var clear: float = float(DECK[choice(d, "height")]) - FLOOD_RISE
		var v: float = clampf(62.0 + clear * 26.0, 5.0, 100.0)
		if facts.has("piles"):
			v -= [2, 10, 34][choice(d, "piers")] * (0.35 if choice(d, "nose") == 1 else 1.0)
		out.append(_m("flood", "Flood resistance", v, ("The deck would be %.1f m under." % -clear) if clear < 0.0 else "%.1f m of air at high water." % clear))
	else:
		out.append(_unknown("flood", "Flood resistance", "How high does this river get? Something here remembers."))
	if facts.has("silt"):
		var f := choice(d, "footing")
		var v: float = [14, 78, 97][f] - (26 if choice(d, "build") == 2 and f < 2 else 0) - (0 if choice(d, "nose") == 1 else 6)
		out.append(_m("footing", "Footings hold", v, "Arches can't forgive a footing that moves." if choice(d, "build") == 2 and f < 2 else "Silt is not a foundation." if f == 0 else ""))
	elif choice(d, "footing") == 2:
		out.append(_m("footing", "Footings hold", 95, "Rock is rock."))
	else:
		out.append(_unknown("footing", "Footings hold", "What is the river bed made of?"))
	var use: float = [38, 74, 96][choice(d, "width")] - [0, 2, 8][choice(d, "height")]
	out.append(_m("traffic", "Traffic", use, "No cart will fit." if choice(d, "width") == 0 else ""))
	return out


static func verdict(a: Dictionary) -> String:
	if not bool(a.complete):
		return "Not enough known. Keep looking."
	if int(a.worst) < PASS:
		return "I could build this. I couldn't stand on it."
	if int(a.score) >= 82:
		return "I would sign this one twice."
	if int(a.score) >= 70:
		return "Sound. Somebody's grandchildren will complain about the paint."
	return "It will do. That's what they said about the last one."


static func grade(work: String, d: Dictionary, facts := {}) -> String:
	var t := {}
	for f in FINDINGS[work]:
		t[f] = true
	if facts.get("nest_cleared", false): t["nest_cleared"] = true
	var a := analyse(work, d, t)
	if int(a.worst) < PASS: return "poor"
	return "fine" if int(a.score) >= 82 else "good" if int(a.score) >= 70 else "fair"
