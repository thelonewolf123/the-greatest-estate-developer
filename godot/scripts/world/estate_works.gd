class_name EstateWorks
extends RefCounted
## Everything Lloyd builds, drawn stage by stage: the heated floor, the avenue, the mine's
## shield, icehouse, drains and fields, basins, aqueduct, cliffs, the laboratory, Lacona.
## Models: asset-src/realism/works.py. Each function fills `root`, which stands at the place's
## position, with the same footprint, line and stages the plain boxes of project_sites.gd had;
## nothing here has collision, and nothing here remembers anything.
##   heating(root, stage, count)   road(root, stage)   tunnel(root, stage)   site(id, state, root, estate)
## A site's state is project_sites.gd's: ten for each finished job, twice the step (and one more
## once the step has begun) for the job in hand.

const FAR := 125.0                ## where a site stops being drawn
const FAR_ARCHES := 620.0         ## the aqueduct is seen from the whole valley

## Trees and bushes (numbers in data/world/props.json) that stand where a site is built.
const FELLED := {
	"arches": [59, 296, 1115, 1673, 2444, 5333, 7217, 10793, 11866],
	"ditch": [4543], "farm": [2396, 3359], "radona": [5457, 5516], "cave": [2924, 4154, 12014],
}

## Where the grass gives way, from the site's own middle: [x0, z0, x1, z1].
const BARE := {"ice": [[-8.2, -8.8, 8.2, 7.2]]}

static var _waters := {}
static var _gold: ShaderMaterial
static var _frozen: ShaderMaterial


# --- small helpers ---------------------------------------------------------------------

static func _at(x: float, y: float, z: float, yaw := 0.0, k := 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * k), Vector3(x, y, z))


static func _put(root: Node3D, id: String, at := Transform3D.IDENTITY, far := FAR, shadow := true) -> MeshInstance3D:
	return EstateSkin.put(root, id, at, far, null, shadow)


static func _many(root: Node3D, id: String, places: Array, far := FAR, shadow := true) -> MultiMeshInstance3D:
	return EstateSkin.scatter(root, id, places, far, shadow)


## Small loose things that need no shadow and vanish early: [id, x, z, yaw] or [id, x, z, yaw, y].
static func _strew(root: Node3D, things: Array, far := 60.0) -> void:
	var kinds := {}
	for t in things:
		if not kinds.has(t[0]): kinds[t[0]] = []
		kinds[t[0]].append(_at(t[1], t[4] if t.size() > 4 else 0.0, t[2], t[3]))
	for id in kinds: _many(root, id, kinds[id], far)


## Ground under a point of the site, measured from the site's own height.
static func _ground(root: Node3D, x: float, z: float) -> float:
	return Game.height_at(root.position.x + x, root.position.z + z) - root.position.y


## The next piece, drawn in light where it will stand.
static func _ghost(root: Node3D, id: String, at: Transform3D, far := 90.0) -> void:
	if _gold == null:
		_gold = ShaderMaterial.new()
		_gold.shader = preload("res://assets/shaders/ghost.gdshader")
	EstateSkin.put(root, id, at, far, _gold, false)


## A row of transforms split into runs of `run`, so far bays may be drawn simpler than near ones.
static func _runs(root: Node3D, id: String, places: Array, run: int, far: float) -> void:
	for i in range(0, places.size(), run): _many(root, id, places.slice(i, i + run), far)


static func _fell(id: String, gone: bool) -> void:
	if Game.world == null or not Game.world.has_method("set_prop_hidden"): return
	for i in FELLED.get(id, []): Game.world.set_prop_hidden(i, gone)


# --- water -----------------------------------------------------------------------------

## kind: [how fast red, green and blue die per metre, colour of what floats in it, ripple 0..1, drift]
const WATER := {
	"good": [Vector3(2.6, 1.15, 1.0), Vector3(.012, .040, .040), .7, Vector2(.05, .11)],
	"channel": [Vector3(2.6, 1.1, .9), Vector3(.012, .045, .048), 1.0, Vector2(1.5, .1)],
	"swamp": [Vector3(20, 17, 24), Vector3(.034, .036, .013), .22, Vector2(.01, .02)],
	"silt": [Vector3(11, 14, 20), Vector3(.120, .085, .048), .45, Vector2(.03, .04)],
	"dyed": [Vector3(7, 16, 6), Vector3(.105, .012, .062), .6, Vector2(.10, .04)],
}

static func _water(kind: String) -> ShaderMaterial:
	if not _waters.has(kind):
		var m := ShaderMaterial.new()
		m.shader = preload("res://assets/shaders/water.gdshader")
		m.set_shader_parameter("ripples", preload("res://assets/waternormals.jpg"))
		World.dress_sky(m)
		m.set_shader_parameter("murk", WATER[kind][0])
		m.set_shader_parameter("body", WATER[kind][1])
		m.set_shader_parameter("roughen", WATER[kind][2])
		m.set_shader_parameter("drift", WATER[kind][3])
		_waters[kind] = m
	return _waters[kind]


static func _surface(root: Node3D, shape: Mesh, kind: String, at: Vector3, far := FAR) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = shape
	node.material_override = _water(kind)
	node.position = at
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = far
	root.add_child(node)
	return node


static func _pool(root: Node3D, kind: String, middle: Vector3, size: Vector2, far := FAR) -> MeshInstance3D:
	var sheet := PlaneMesh.new()
	sheet.size = size
	return _surface(root, sheet, kind, middle, far)


## A sheet of falling water: leaves `lip` along `out`, falls `drop` metres.
static func _fall(root: Node3D, lip: Vector3, out: Vector3, wide: float, drop: float, far := 160.0) -> void:
	var side := out.cross(Vector3.UP).normalized() * wide * .5
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 10
	var run := 0.0
	var last := lip
	for i in n + 1:
		var t := float(i) / n
		var c := lip + out * (.62 * sqrt(drop) * t) + Vector3.DOWN * drop * t * t
		run += c.distance_to(last)
		last = c
		var spread := 1.0 + .22 * t
		for q in [-1.0, 1.0]:
			st.set_uv(Vector2(q * .5 + .5, run))
			st.add_vertex(c + side * q * spread)
	for i in n:
		for k in [0, 1, 2, 1, 3, 2]: st.add_index(i * 2 + k)
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/falls.gdshader")
	m.set_shader_parameter("clouds_", Plants.clouds())
	m.set_shader_parameter("width", wide)
	m.set_shader_parameter("reach", run)
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = far
	root.add_child(node)


# --- the story's three jobs --------------------------------------------------------------

## The Ondol under the Copper Stag's floor: 1 chalk lines (count: trenches dug, of three
## strokes), 2 flues open and timber waiting, 3 slabs laid and boards going down one by one,
## 4 all boards down, 5 sealed and burning.
static func heating(root: Node3D, stage: int, count: int) -> void:
	if stage < 1: return
	var done := stage >= 5
	var dug := 5 if stage >= 2 else mini(5, ceili(count * 5.0 / 3.0))
	var laid := 6 if stage >= 4 else (count if stage == 3 else 0)
	_put(root, "ondol_frame", Transform3D.IDENTITY, 45, false)
	if laid < 6:
		var chalk := []
		var flues := []
		var heaps := []
		for i in 5:
			(flues if i < dug else chalk).append(_at(-.8 + i * .4, 0, 0, PI if i % 2 else 0.0))
			if i < dug and stage < 3: heaps.append(_at(-.8 + i * .4 + .19, .03, -2.0 + i * .9, i * .35))
		_many(root, "ondol_chalk", chalk, 45, false)
		_many(root, "ondol_flue", flues, 45, false)
		_many(root, "ondol_spoil", heaps, 45, false)
		if stage == 1 and dug < 5: _ghost(root, "ondol_flue", _at(-.8 + dug * .4, .012, 0), 40)
	if stage >= 3: _put(root, "ondol_slabs", Transform3D.IDENTITY, 45, false)
	if stage == 2: _put(root, "ondol_logs", _at(-1.62, 0, -1.6), 45, false)
	var boards := []
	for i in laid:
		var z := -2.2 + i * .88
		for q in [-1, 1]: boards.append(_at(.006 * ((i * 5 + q) % 3), .107, z + q * .215, PI if (i + q) % 3 == 0 else 0.0))
	# The boards Javier cut wait in a stack that shrinks as they go down.
	if stage == 3:
		for i in 6 - laid:
			for q in 2: boards.append(_at(-1.62 + .012 * ((i * 3 + q) % 3 - 1), .025 + (i * 2 + q) * .0415, -1.6 + .02 * ((i + q) % 3), PI / 2 + .02 * ((i * 2 + q) % 3 - 1)))
	_many(root, "ondol_plank", boards, 45, false)
	if stage == 3 and laid < 6:
		for q in [-1, 1]: _ghost(root, "ondol_plank", _at(0, .125, -2.2 + laid * .88 + q * .215), 40)
	_put(root, "ondol_firebox_lit" if done else "ondol_firebox", _at(1.52, 0, 1.4), 45, false)
	if stage == 4: _ghost(root, "ondol_firebox_lit", _at(1.52, 0, 1.4), 40)
	if not done: return
	_put(root, "ondol_seal", Transform3D.IDENTITY, 45, false)
	var glow := OmniLight3D.new()
	glow.position = Vector3(.95, .42, 1.4)
	glow.light_color = Color("ff9a48")
	glow.omni_range = 4.5
	glow.light_energy = 1.3
	root.add_child(glow)
	root.add_child(_smoke(Vector3(1.52, 1.36, .9), 12, .16, 3.2, .20))


## Soft smoke or steam rising from a point.
static func _smoke(at: Vector3, amount: int, size: float, life: float, thick: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.position = at
	p.amount = amount
	p.lifetime = life
	p.preprocess = life
	p.direction = Vector3(.08, 1, .04)
	p.spread = 8.0
	p.gravity = Vector3(.05, .10, .02)
	p.initial_velocity_min = .22
	p.initial_velocity_max = .42
	p.angle_max = 360.0
	p.angular_velocity_min = -16.0
	p.angular_velocity_max = 16.0
	var grow := Curve.new()
	grow.max_value = 5.0
	grow.add_point(Vector2(0, .6))
	grow.add_point(Vector2(1, 4.2))
	p.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0))
	fade.add_point(.12, Color(1, 1, 1, thick))
	fade.add_point(.5, Color(1, 1, 1, thick * .5))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0))
	p.color_ramp = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/smoke.gdshader")
	m.set_shader_parameter("clouds_", Plants.clouds())
	quad.material = m
	p.mesh = quad
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_range_end = 40
	return p


## The avenue, 23 metres of it from x -10.5 to 12.5 and five wide: 1 pegs and lines,
## 2 the bed cut, 3 setts laid, 4 kerbs, gutters and lamps.
static func road(root: Node3D, stage: int) -> void:
	if stage < 1: return
	var lengths := []
	for i in 5:
		var x := -8.2 + i * 4.6
		var a := _ground(root, x - 2.3, 0)
		var b := _ground(root, x + 2.3, 0)
		var lean := Basis(Vector3.BACK, atan2(b - a, 4.6))          # the way follows the land
		lengths.append(Transform3D(lean * Basis(Vector3.UP, PI if i % 2 else 0.0), Vector3(x, (a + b) * .5, 0)))
	if stage < 4:
		var pegs := []
		for side in [-1, 1]:
			for i in range(-8, 12, 4): pegs.append(_at(i, _ground(root, i, side * 2.6), side * 2.6))
		_many(root, "road_peg", pegs, 70)
	if stage == 1:
		_strew(root, [["survey_arrow", -10, 0, .3], ["survey_arrow", 0, .1, 1], ["survey_arrow", 12, 0, 2], ["wheelbarrow", -9, 4.4, .6], ["shovel", -6, 4.0, 1], ["pick", -5.4, 4.3, 2], ["stone_pile", 4, 4.7, .1]], 80)
		for at in lengths: _ghost(root, "road_bed", at, 60)
	elif stage == 2:
		_many(root, "road_bed", lengths)
		_ghost(root, "road_setts", lengths[3], 60)
		_strew(root, [["stone_pile", 3, 4.6, .1], ["stone_pile", 6.4, 4.7, -.2], ["ashlar_pile", 10, 5.0, .15], ["wheelbarrow_earth", -5, 4.5, .6], ["handcart", -9.5, 4.8, .2], ["shovel", -3, 4.1, 1]], 90)
	else:
		_many(root, "road_setts", lengths, 160)
	if stage == 3:
		_strew(root, [["stone_pile", 3, 4.6, .1], ["ashlar_pile", 9, 5.0, .15], ["wheelbarrow", -5, 4.5, .6], ["hammer", 1.2, 1.7, 1, .13], ["bucket", 0, 4.0, 0], ["timber_pile", -9, 5, 0]], 90)
		_ghost(root, "road_kerb", lengths[4], 60)
	elif stage >= 4:
		_many(root, "road_kerb", lengths, 160)
		_strew(root, [["milestone", -9.6, 3.9, 0], ["street_lantern", -4, 3.65, PI], ["street_lantern", 8, -3.65, 0], ["stone_bench", 3.4, 4.3, PI]], 90)


## The shield in the coal seam: 1 rods set out, 2 the rock down and heaped, 3 frames up,
## 4 lined and braced.
static func tunnel(root: Node3D, stage: int) -> void:
	if stage < 1: return
	var frames := []
	var linings := []
	var rods := []
	var heaps := []
	for i in range(-6, 9, 3):
		frames.append(_at(i, 0, 0, PI if i % 2 else 0.0))
		if i < 6: linings.append(_at(i + 1.5, 0, 0, PI if i % 2 else 0.0))
		for side in [-1, 1]:
			rods.append(Transform3D(Basis(Vector3.RIGHT, side * .05), Vector3(i, 0, side * 3.66)))
			heaps.append(_at(i, 0, side * 3.3, 0.0 if side < 0 else PI))
	if stage < 3: _many(root, "shield_rod", rods, 60, false)
	if stage == 2:
		_many(root, "shield_spoil", heaps, 80)
		for i in [0, 3]: _ghost(root, "shield_frame", _at(i, 0, 0), 60)
	if stage >= 3: _many(root, "shield_frame", frames, 90)
	if stage == 3: _ghost(root, "shield_lining", linings[3], 60)
	if stage >= 4: _many(root, "shield_lining", linings, 90)


# --- the sites ---------------------------------------------------------------------------

static func site(id: String, state: int, root: Node3D, _estate: Dictionary) -> void:
	_fell(id, state > 0 or id in ["radona", "cave", "farm"])
	match id:
		"arches": _arches(root, state)
		"ice": _icehouse(root, state)


## Ground rectangles (world x/z) where no grass should grow, for Grass.set_clear_rects(list, "works").
static func bare(id: String, _state: int, _estate: Dictionary, at: Vector3) -> Array:
	var list := []
	for r in BARE.get(id, []): list.append(Rect2(at.x + r[0], at.z + r[1], r[2] - r[0], r[3] - r[1]))
	return list


## Three tiers of arches on the line of the plan, 17 metres high: a pier every six metres from
## -30 to 30, a water tower at each end. 0 pegs, 2 footings, 3 the piers, 4 the first arches on
## their centring, 5 the second tier begun, 10 all of it up, 12 the water let in, 20 cleared up.
static func _arches(root: Node3D, state: int) -> void:
	const Z := -4.0
	const OUT := -Z + 2.3               # a scaffold's middle, before the face
	if state < 2:
		var pegs := []
		for i in range(-5, 6): pegs.append(_at(i * 6.0, _ground(root, i * 6.0, Z), Z, .06 * (i % 3)))
		_many(root, "survey_stakes", pegs, 90)
		_strew(root, [["survey_arrow", 3, Z + 1.3, .4], ["survey_arrow", 3, Z - 1.3, 1], ["survey_arrow", -3, Z + 1.3, 2], ["survey_arrow", -3, Z - 1.3, 0], ["ashlar_pile", 11, .4, .3], ["ashlar_pile", 14.5, 1.0, -.2], ["timber_pile", -10, .5, .1], ["wheelbarrow", -7, .8, .8]], 110)
		return
	var full := state >= 10
	var ends := [_at(-38.05, 0, Z), _at(38.05, 0, Z)]
	if state >= 3:
		var piers := []
		for i in range(-4, 5): piers.append(_at(i * 6.0, 0, Z, PI if i % 2 else 0.0))
		_runs(root, "aq_pier", piers, 3, FAR_ARCHES)
		_many(root, "aq_pier_deep", [_at(-30, 0, Z), _at(30, 0, Z, PI)], FAR_ARCHES)
		_many(root, "aq_tower_low", ends, FAR_ARCHES)
	else:
		var stubs := []
		for i in range(-5, 6): stubs.append(_at(i * 6.0, _ground(root, i * 6.0, Z), Z, PI if i % 2 else 0.0))
		_many(root, "aq_stub", stubs, 220)
		_ghost(root, "aq_pier", _at(0, 0, Z))
	# which of the twelve bays are closed, tier by tier
	var one: Array = range(-6, 6) if state >= 5 else ([-6, -5, -4, 3, 4, 5] if state == 4 else [])
	var two: Array = range(-6, 6) if full else ([-6, -5, -4, 3, 4, 5] if state == 5 else [])
	_runs(root, "aq_arch", one.map(func(i: int) -> Transform3D: return _at(i * 6.0 + 3, 0, Z, PI if i % 2 else 0.0)), 4, FAR_ARCHES)
	_runs(root, "aq_arch2", two.map(func(i: int) -> Transform3D: return _at(i * 6.0 + 3, 0, Z, 0.0 if i % 2 else PI)), 6, FAR_ARCHES)
	if state >= 5: _runs(root, "aq_pier2", range(-5, 6).map(func(i: int) -> Transform3D: return _at(i * 6.0, 0, Z, PI if i % 2 else 0.0)), 6, FAR_ARCHES)
	if full:
		_runs(root, "aq_top", range(-6, 6).map(func(i: int) -> Transform3D: return _at(i * 6.0 + 3, 0, Z, PI if i % 3 else 0.0)), 4, FAR_ARCHES)
		_many(root, "aq_tower_up", ends, FAR_ARCHES)
		_put(root, "aq_foot", ends[0], FAR_ARCHES)
		_put(root, "aq_outlet", ends[1], 300)
	if state >= 12:
		_pool(root, "channel", Vector3(0, 16.2, Z), Vector2(74, .84), FAR_ARCHES)
		_fall(root, Vector3(38.05, -3.72, Z + 2.95), Vector3(0, 0, 1), 1.1, .78)
		_pool(root, "good", Vector3(38.05, -4.5, Z + 3.55), Vector2(4.6, 2.5))
		_pool(root, "channel", Vector3(38.05, -4.82, Z + 9.2), Vector2(.8, 9.0))
	if state >= 20: return
	# --- the building yard
	var lifts := []
	var centres := []
	var shores := []
	if state == 3:
		for i in [-2, 1]: lifts.append(_at(i * 6.0, _ground(root, i * 6.0, Z + 2.2), Z + 2.2))
	if state == 4:
		for i in [-3, -2, -1, 0, 1, 2]:
			centres.append(_at(i * 6.0 + 3, 3.4, Z))
			shores.append(_at(i * 6.0 + 3, 0, Z))
		for i in [-3, 2]:
			for j in 2: lifts.append(_at(i * 6.0 + 3, j * 3.1, Z + 2.25))
		_ghost(root, "aq_arch", _at(3, 0, Z))
	if state == 5:
		for i in [-3, -2, -1, 0, 1, 2]: centres.append(Transform3D(Basis.IDENTITY.scaled(Vector3(1.02, 1.02, .8)), Vector3(i * 6.0 + 3, 9.7, Z)))
		for i in [-3, 2]:
			for j in 4: lifts.append(_at(i * 6.0 + 3, j * 3.1, Z + 2.25))
		_ghost(root, "aq_arch2", _at(3, 0, Z))
	if full:
		for j in 5: lifts.append(_at(-15, j * 3.1, Z + 2.25))
	_many(root, "aq_centre", centres, 260)
	_many(root, "aq_shores", shores, 160)
	_many(root, "aq_stage", lifts, 260)
	if state >= 3 and not full: _put(root, "crane", _at(-9, 0, .75), 260)
	if state >= 3 and not full: _put(root, "crane", _at(15, 0, .75, .12), 260)
	_strew(root, [["ashlar_pile", 10, 1.2, .3], ["ashlar_pile", -14.2, 2.6, -.2], ["stone_pile", -5.6, 1.2, .5], ["timber_pile", 19, 2.2, .1], ["plank_pile", 21.5, 1.4, 1.2], ["wheelbarrow", 6.4, .8, .8], ["carry_stone", 7.6, 0, 1.0], ["carry_stone", -4.8, -.4, .2], ["barrel_water", -12, -.6, 0], ["bucket", -11.3, -.4, 0]], 110)


## The cold store: 10 by 12 metres, its door towards +z. 0 sills in the trench, 1 the first
## course, 2 and 3 double walls waist high, 4 the vault closed, 10 clay going on, moulds inside,
## 12 the turf roof, 20 the first ice.
static func _icehouse(root: Node3D, state: int) -> void:
	if state < 4:
		_put(root, "ice_footing", _at(0, 0 if state == 0 else -.12, 0))
		if state > 0: _put(root, "ice_low", _at(0, -.62 if state == 1 else 0.0, 0))
		if state > 0 and state < 3: _ghost(root, "ice_low", _at(0, 0, 0))
		_strew(root, [["ashlar_pile", 8.2, 2.5, PI/2], ["stone_pile", -8.0, 3.5, 1.2], ["timber_pile", -8.3, -2.0, PI/2], ["wheelbarrow_earth", 7.0, 6.6, .7], ["shovel", -6.6, 6.2, .4], ["hay_bale", 7.7, -2.6, .3], ["hay_bale", 7.6, -3.9, .2], ["sack", 6.7, -1.2, .8], ["sack_slumped", 6.9, -.4, 2.0]], 90)
		return
	_put(root, "ice_shell", Transform3D.IDENTITY)
	_put(root, "ice_bare" if state < 12 else "ice_turf", Transform3D.IDENTITY, 240)
	_put(root, "ice_bins_full" if state >= 20 else "ice_bins", Transform3D.IDENTITY, 40, false)
	if state == 11 or state == 10: _ghost(root, "ice_turf", Transform3D.IDENTITY)
	if state < 12:
		_strew(root, [["ashlar_pile", 9.6, 4.0, PI/2], ["wheelbarrow_earth", 6.8, 7.4, .7], ["shovel", 7.5, 6.3, .4], ["stone_pile", -8.2, 4.0, 1.2], ["sack_grain", -6.6, 6.8, .3], ["bucket", 5.9, 7.2, 0], ["hay_bale", 8.4, -2.6, .3], ["scaffold", -6.9, -1.5, PI/2]], 90)
	else:
		_sod(root)
		_strew(root, [["handcart", 6.4, 8.4, .5], ["bucket", 2.5, 7.0, 0], ["hay_bale", -3.6, 7.3, .2], ["hay_bale", -4.8, 7.5, .1], ["street_lantern", 2.7, 7.3, PI]], 90)
	if state >= 20:
		if _frozen == null:
			_frozen = ShaderMaterial.new()
			_frozen.shader = preload("res://assets/shaders/ice.gdshader")
			EstateSkin.dress(_frozen)
			_frozen.set_shader_parameter("clouds_", Plants.clouds())
		var rows := []
		for side in [-1, 1]:
			for i in 9: rows.append(_at(side * 3.42, 0, -3.75 + i * .93, PI if (i + side) % 3 == 0 else 0.0))
		var ice := _many(root, "ice_stack", rows, 60, false)
		if ice: ice.material_override = _frozen


## Living turf on the icehouse: tufts and low thorn over the mound.
static func _sod(root: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 90
	var tufts := []
	var weeds := []
	var thorn := []
	for i in 520:
		var x := rng.randf_range(-7.7, 7.7)
		var z := rng.randf_range(-8.2, 5.4)
		if absf(x) < .7 and (absf(z + 3.1) < .7 or absf(z - 2.3) < .7): continue
		var at := _at(x, _mound(x, z) - .04, z, rng.randf() * TAU, rng.randf_range(.45, 1.0))
		(tufts if i % 9 else weeds).append(at)
	for i in 14:
		var side := -1.0 if i % 2 else 1.0
		var x := side * rng.randf_range(4.9, 6.9)
		var z := rng.randf_range(-6.6, 4.4)
		thorn.append(_at(x, _mound(x, z) - .1, z, rng.randf() * TAU, rng.randf_range(.38, .62)))
	Plants.scatter(root, "wall_grass", tufts, 70)
	Plants.scatter(root, "wall_weeds", weeds, 60)
	Plants.scatter(root, "Bush_Common", thorn, 90)


## The mound's height, the same sum as mound_y() in works.py.
static func _mound(x: float, z: float) -> float:
	const VR := 4.564
	var u := absf(x)
	var r := VR + .92
	var y := -.1643 + sqrt(maxf(r * r - minf(u, 4.6) ** 2, 0.0))
	if u > 4.6:
		var s := clampf((u - 4.6) / 3.3, 0, 1)
		y = y * pow(1.0 - s, 1.35) - .06 * s
	var b := clampf((-5.6 - z) / 2.9, 0, 1)
	return y * pow(1.0 - b, 1.2) - .06 * b
