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

static var _waters := {}
static var _gold: ShaderMaterial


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

static func heating(_root: Node3D, _stage: int, _count: int) -> void:
	pass


static func road(_root: Node3D, _stage: int) -> void:
	pass


static func tunnel(_root: Node3D, _stage: int) -> void:
	pass


# --- the sites ---------------------------------------------------------------------------

static func site(id: String, state: int, root: Node3D, _estate: Dictionary) -> void:
	_fell(id, state > 0 or id in ["radona", "cave", "farm"])
	match id:
		"arches": _arches(root, state)


## Ground rectangles (world x/z) where no grass should grow, for Grass.set_clear_rects(list, "works").
static func bare(_id: String, _state: int, _estate: Dictionary, _at_: Vector3) -> Array:
	return []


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
