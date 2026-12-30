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
const BARE := {
	"ice": [[-8.2, -8.8, 8.2, 7.2]], "marez": [[-16.5, -15, 16.5, 15]], "ditch": [[-11.2, -8.8, 11.2, 8.8]],
	"farm": [[-11.2, -8.8, 11.2, 8.8]], "cistern": [[-8.6, -1, 8.6, 8.6]], "filter": [[-14, 0, 8, 8]],
	"radona": [[-7.4, -.2, 7.4, 8.2]], "dye": [[-7.4, -3.6, 7.4, 8.2]], "capua": [[-13, .6, 13, 14]],
	"arches": [[35, -7, 41, 2.2]], "cave": [[-7.2, -5, 8.6, 5]], "lacona": [[-7, -10, 7, 10]],
}

static var _waters := {}
static var _gold := {}                                      ## height it starts at -> material
static var _frozen: ShaderMaterial
static var _pit: ShaderMaterial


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
		var at := _at(t[1], t[4] if t.size() > 4 else 0.0, t[2], t[3])
		if t[0] in ["shovel", "pick", "rake"]: at = at * Transform3D(Basis(Vector3.RIGHT, .20), Vector3(0, -.17, 0))       # stuck in the earth
		kinds[t[0]].append(at)
	for id in kinds: _many(root, id, kinds[id], far)


## Ground under a point of the site, measured from the site's own height.
static func _ground(root: Node3D, x: float, z: float) -> float:
	return Game.height_at(root.position.x + x, root.position.z + z) - root.position.y


## The next piece, drawn in light where it will stand; only what is over `above` if its foot is built.
static func _ghost(root: Node3D, id: String, at: Transform3D, far := 90.0, above := -100.0) -> void:
	if not _gold.has(above):
		_gold[above] = _glow(Color(1.0, .80, .36), 1.0)
		_gold[above].set_shader_parameter("above", above)
	EstateSkin.put(root, id, at, far, _gold[above], false)


## The same light in another colour, for lit glass and warded lines.
static func _glow(hue: Color, strength: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://assets/shaders/ghost.gdshader")
	m.set_shader_parameter("gold", Vector3(hue.r, hue.g, hue.b))
	m.set_shader_parameter("strength", strength)
	return m


## A row of transforms split into runs of `run`, so far bays may be drawn simpler than near ones.
static func _runs(root: Node3D, id: String, places: Array, run: int, far: float) -> void:
	for i in range(0, places.size(), run): _many(root, id, places.slice(i, i + run), far)


static func _fell(id: String, gone: bool) -> void:
	if Game.world == null or not Game.world.has_method("set_prop_hidden"): return
	for i in FELLED.get(id, []): Game.world.set_prop_hidden(i, gone)


# --- how far a job has come ---------------------------------------------------------------

## Whose work each site's picture follows. The first jobs also give the site its state number.
const JOBS := {
	"lane": ["orders"], "works": ["grade"], "mine": ["fuel"], "gate": ["bangul", "shield"], "seam": ["shield"],
	"quarry": ["quarry"], "ice": ["footing", "seal", "friends"], "flog": ["missing", "reckoning"], "cave": ["traps", "asleep", "reckoning"],
	"marez": ["hamang", "drain", "migration", "ceremony", "bog", "boundary"], "ditch": ["drain", "migration", "ceremony"], "farm": ["boundary", "migration", "drain"],
	"radona": ["river", "flow"], "dye": ["river", "flow"], "lacona": [], "capua": ["reservoir", "flow"],
	"cistern": ["reservoir"], "arches": ["span", "flow"], "filter": ["flow", "span"],
}
const DONE := 99


## Strokes of a job already made: -1 while it lies ahead, DONE when it is finished.
static func strokes(estate: Dictionary, job: String, quest: String) -> int:
	if estate.done.has(quest): return DONE
	if job != quest: return -1
	var n := int(estate.get("count", 0))
	var plan: Array = Game.Estate.plan(quest)
	for i in mini(int(estate.get("stage", 0)), plan.size()): n += Game.Estate.step_count(plan[i])
	return n


## Everything a site's picture depends on, as one word: when it changes, the site is put up anew.
static func look(id: String, estate: Dictionary, job: String) -> String:
	var out := PackedStringArray()
	for quest in JOBS[id]: out.append(str(strokes(estate, job, quest)))
	return "/".join(out) + ("p" if estate.get("polluted", false) else "")


## Ten for each finished job, twice the step (and one more once the step has begun) for the job in hand.
static func state_of(id: String, estate: Dictionary, job: String) -> int:
	var state := 0
	const STEPS := {"ice":["footing","seal"],"marez":["hamang","drain","migration","ceremony"],"farm":["boundary","migration"],"ditch":["drain","migration"],"cistern":["reservoir"],"arches":["span","flow"],"filter":["flow"],"cave":["traps","asleep","reckoning"],"radona":["river","flow"]}
	for step: String in STEPS.get(id, []):
		if estate.done.has(step): state += 10
		elif job == step: state += int(estate.stage) * 2 + mini(1, int(estate.count))
	return state


# --- ground cut open ---------------------------------------------------------------------

static var _dug: ShaderMaterial

## Open the land over these rectangles (world x/z), so what is built below its level can be seen.
## People still walk on it as before: keep the holes where nobody has business.
static func open_ground(holes: Array) -> void:
	var land: Node = Game.world.get_node_or_null("Terrain") if Game.world else null
	if land == null: return
	if _dug == null and holes.size():
		_dug = Game.world.ground_material.duplicate()
		var shader := Shader.new()
		shader.code = Game.world.ground_material.shader.code.replace("#include \"", "#include \"res://assets/shaders/").replace("void fragment() {", "uniform int hole_count = 0;\nuniform vec4 holes[8];\nvoid fragment() {\n\tfor (int i = 0; i < hole_count; i++) if (all(greaterThan(at.xz, holes[i].xy)) && all(lessThan(at.xz, holes[i].zw))) discard;")
		_dug.shader = shader
	var list: Array[Vector4] = []
	for r: Rect2 in holes: list.append(Vector4(r.position.x, r.position.y, r.end.x, r.end.y))
	list.resize(8)
	if _dug:
		_dug.set_shader_parameter("hole_count", mini(holes.size(), 8))
		_dug.set_shader_parameter("holes", list)
	for tile: MeshInstance3D in land.get_children():
		var box: AABB = tile.get_aabb()
		var spot := Rect2(box.position.x, box.position.z, box.size.x, box.size.z)
		tile.material_override = _dug if holes.any(func(r: Rect2) -> bool: return r.intersects(spot)) else Game.world.ground_material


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


## Water in a half-round basin: flat side at z=0, `deep` times its radius out.
static func _half_round(r: float, deep: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.add_vertex(Vector3.ZERO)
	for i in 17: st.add_vertex(Vector3(cos(i * PI / 16) * r, 0, sin(i * PI / 16) * r * deep))
	for i in 16:
		for k in [0, i + 1, i + 2]: st.add_index(k)
	return st.commit()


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
	# In the book Lloyd floors it with flat stones; The First Instalment lays boards over thin slabs.
	if Game.mode == "novel": _flags(root, stage, laid)
	else: _boards(root, stage, laid)
	_put(root, "ondol_firebox_lit" if done else "ondol_firebox", _at(1.52, 0, 1.4), 45, false)
	if stage == 4: _ghost(root, "ondol_firebox_lit", _at(1.52, 0, 1.4), 40)
	if not done: return
	_put(root, "ondol_clay" if Game.mode == "novel" else "ondol_seal", Transform3D.IDENTITY, 45, false)
	var glow := OmniLight3D.new()
	glow.position = Vector3(.95, .42, 1.4)
	glow.light_color = Color("ff9a48")
	glow.omni_range = 4.5
	glow.light_energy = 1.3
	root.add_child(glow)
	root.add_child(_smoke(Vector3(1.52, 1.36, .9), 12, .16, 3.2, .20))


## The book's floor: flat stones over the flues, a strip to a stroke, from a stack that shrinks as they
## go down; and the red pine Javier splits for the roof, first in the log, then in leaves.
static func _flags(root: Node3D, stage: int, laid: int) -> void:
	for i in laid: _put(root, "ondol_stones_%d" % (i % 3), _at(0, 0, -2.2 + i * .88, PI if i % 2 else 0.0), 45, false)
	var stack := []
	for i in (6 - laid) * 2: stack.append(_at(-1.62 + .02 * ((i * 3) % 5 - 2), .022 + i * .043, .35 + .014 * ((i * 5) % 4), PI / 2 + .07 * ((i * 2) % 5 - 2)))
	if stage in [1, 2, 3]: _many(root, "ondol_flag", stack, 45, false)
	if stage == 2: _put(root, "ondol_split", _at(-1.86, .0, -1.75, .3), 45, false)
	var leaves := []
	for i in (0 if stage < 2 else 3 if stage == 2 else 16):
		if i < 12: leaves.append(_at(-1.60 + .012 * ((i * 7) % 5 - 2), .03 + .032 * (i / 2.0 if i % 2 == 0 else (i - 1) / 2.0), -1.95 + (.25 if i % 2 else 0.0) + .01 * ((i * 3) % 4), PI / 2 + .05 * ((i * 2) % 5 - 2)))
		else: leaves.append(Transform3D(Basis(Vector3.UP, PI / 2 + .1 * (i - 13)) * Basis(Vector3.RIGHT, 1.25), Vector3(-1.98 + .03 * (i - 12), .16, -2.0 + .03 * (i - 12))))
	if stage >= 2 and stage < 5: _many(root, "ondol_panel", leaves, 45, false)
	if stage == 2: _ghost(root, "ondol_panel", _at(-1.60, .16, -1.80, PI / 2), 40)
	if stage == 3 and laid < 6: _ghost(root, "ondol_stones_%d" % (laid % 3), _at(0, .02, -2.2 + laid * .88, PI if laid % 2 else 0.0), 40)


static func _boards(root: Node3D, stage: int, laid: int) -> void:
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


## The avenue, 23 metres of it from x -10.5 to 12.5 and five wide: 1 pegs and lines, 2 the bed dug,
## going down a ramp to its full depth at the far end, 3 paved, the far end showing every layer in
## section, 4 kerbs, gutters and lamps, and the way open again.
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
			for i in range(-8, 12, 4): pegs.append(_at(i, _ground(root, i, side * 2.6), side * (2.6 if stage == 1 else 4.1)))
		_many(root, "road_peg", pegs, 70)
	if stage in [2, 3]:
		var end := _at(12.5, .02, 0)
		_put(root, "road_ramp" if stage == 2 else "road_cut", end, 120)
		_put(root, "plank_way", _at(15.1, .10, -1.72), 90)
		_many(root, "rope_rail", [_at(12.4, .02, 2.1, PI / 2), _at(18.05, .32, 2.1, PI / 2)], 70, true)
		_many(root, "heap_sand", [_at(9.6, 0, -4.6, .4)], 90, true)
		_many(root, "heap_gravel", [_at(6.6, 0, -4.7, 1.2)], 90, true)
	if stage == 1:
		_strew(root, [["survey_arrow", -10, 0, .3], ["survey_arrow", 0, .1, 1], ["survey_arrow", 12, 0, 2], ["wheelbarrow", -9, 4.4, .6], ["shovel", -6, 4.0, 1], ["pick", -5.4, 4.3, 2], ["stone_pile", 4, 4.7, .1]], 80)
		for at in lengths: _ghost(root, "road_bed", at, 60)
	elif stage == 2:
		_many(root, "road_bed", lengths)
		_ghost(root, "road_setts", lengths[3], 60)
		_strew(root, [["stone_pile", 3, 5.0, .1], ["stone_pile", 6.4, 5.1, -.2], ["ashlar_pile", 10, 5.4, .15], ["wheelbarrow_earth", -5, 4.9, .6], ["handcart", -9.5, 5.2, .2], ["shovel", -3, 4.5, 1]], 90)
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
	if stage < 3: _underground(_many(root, "shield_rod", rods, 60, false))
	if stage == 2:
		_underground(_many(root, "shield_spoil", heaps, 80))
		for i in [0, 3]: _ghost(root, "shield_frame", _at(i, 0, 0), 60)
	if stage >= 3: _underground(_many(root, "shield_frame", frames, 90))
	if stage == 3: _ghost(root, "shield_lining", linings[3], 60)
	if stage >= 4: _underground(_many(root, "shield_lining", linings, 90))


## In the mine the lanterns' light is measured into the models; people's lamps leave them alone.
## Drawn with the mine's own material where the game has one (assets/shaders/mine.gdshader).
static func _underground(node: GeometryInstance3D) -> void:
	if node == null: return
	node.layers = 2
	const MINE := "res://assets/shaders/mine.gdshader"
	if not ResourceLoader.exists(MINE): return
	if _pit == null:
		_pit = ShaderMaterial.new()
		_pit.shader = load(MINE)
		EstateSkin.dress(_pit)
		_pit.set_shader_parameter("fire", .5)
	node.material_override = _pit


# --- the sites ---------------------------------------------------------------------------

static func site(id: String, state: int, root: Node3D, estate: Dictionary, job := "") -> void:
	_fell(id, state > 0 or id in ["radona", "cave", "farm"])
	match id:
		"arches": _arches(root, state)
		"ice": _icehouse(root, state)
		"marez", "ditch", "farm": _marsh(id, root, state, estate.done.has("drain"), estate.done.has("migration"))
		"cistern": _reservoir(root, state)
		"filter": _purification(root, state)
		"radona": _prona(root, state, estate.get("polluted", false))
		"dye": _wharf(root, estate.get("polluted", false))
		"capua": _tarn(root)
		"quarry": _quarry(root)
		"flog": _gorge(root)
		"cave": _laboratory(root, state)
		"lacona": _court(root)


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
		_surface(root, _half_round(2.42, .9), "good", Vector3(38.05, -4.5, Z + 2.35), 130)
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
## course, 2 and 3 double walls waist high with the vault to come in light, 4 the vault closed, 10 clay going on, moulds inside,
## 12 the turf roof, 20 the first ice.
static func _icehouse(root: Node3D, state: int) -> void:
	if state < 4:
		_put(root, "ice_footing", _at(0, 0 if state == 0 else -.12, 0))
		if state > 0: _put(root, "ice_low", _at(0, -.62 if state == 1 else 0.0, 0))
		if state == 1: _ghost(root, "ice_low", Transform3D.IDENTITY, 90, .42)
		elif state > 1: _ghost(root, "ice_shell", Transform3D.IDENTITY, 90, 1.03)
		_strew(root, [["ashlar_pile", 8.2, 2.5, PI/2], ["stone_pile", -8.0, 3.5, 1.2], ["timber_pile", -8.3, -2.0, PI/2], ["wheelbarrow_earth", 7.0, 6.6, .7], ["shovel", -6.6, 6.2, .4], ["hay_bale", 7.7, -2.6, .3], ["hay_bale", 7.6, -3.9, .2], ["sack", 6.7, -1.2, .8], ["sack_slumped", 6.9, -.4, 2.0]], 90)
		return
	_put(root, "ice_shell", Transform3D.IDENTITY)
	_put(root, "ice_bare" if state < 12 else "ice_turf", Transform3D.IDENTITY, 240)
	if state >= 10: _put(root, "ice_bins_full" if state >= 20 else "ice_bins", Transform3D.IDENTITY, 40, false)
	if state >= 10 and state < 20: _moulds(root)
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


## Pine moulds standing in the bins, two and three deep.
static func _moulds(root: Node3D) -> void:
	var places := []
	for side in [-1, 1]:
		for i in 7:
			for j in (2 if i % 3 else 3): places.append(_at(side * 3.38 + .02 * ((i * 5 + j) % 5 - 2), .47 + j * .34, -3.5 + i * 1.14 + .02 * ((i + j * 3) % 5 - 2), .05 * ((i * 3 + j) % 3 - 1)))
	_many(root, "ice_mould", places, 40, false)


## Living turf on the icehouse: tufts and low thorn over the mound.
static func _sod(root: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 90
	var tufts := []
	var weeds := []
	var thorn := []
	for i in 900:
		var x := rng.randf_range(-7.7, 7.7)
		var z := rng.randf_range(-8.2, 5.4)
		if absf(x) < .7 and (absf(z + 3.1) < .7 or absf(z - 2.3) < .7): continue
		# They lean out with the slope, so its shaded side shades them too.
		var lean := Vector3(_mound(x - .2, z) - _mound(x + .2, z), .4, _mound(x, z - .2) - _mound(x, z + .2)).normalized()
		var at := _at(x, _mound(x, z) - .04, z, rng.randf() * TAU, rng.randf_range(.6, 1.35))
		at.basis = Basis(Quaternion(Vector3.UP, lean)) * at.basis
		(weeds if i % 40 == 0 else tufts).append(at)
	for i in 14:
		var side := -1.0 if i % 2 else 1.0
		var x := side * rng.randf_range(4.9, 6.9)
		var z := rng.randf_range(-6.6, 4.4)
		thorn.append(_at(x, _mound(x, z) - .1, z, rng.randf() * TAU, rng.randf_range(.38, .62)))
	Plants.scatter(root, "grass_clump", tufts, 80)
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


## Marsh, drains and tenant plots share one ground: eleven beds two metres apart, 17 long.
## The swamp stands under water until Hamang drinks it (10), is mud until the drains work,
## then black ploughland, and green once the tenants have come.
static func _marsh(id: String, root: Node3D, state: int, drained: bool, sown: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(id)
	if id == "marez" and not drained:
		_swamp(root, state < 10, rng)
		return
	if id == "ditch" and not drained:
		_drains(root, state)
		return
	var beds := []
	var ends := []
	var green := []
	for i in range(-5, 6):
		for j in 4:
			var outer := j == 0 or j == 3
			var at := _at(i * 2.0, .02, -6.375 + j * 4.25, (PI if j == 0 else 0.0) if outer else (PI if (i + j) % 2 else 0.0))
			(ends if outer else beds).append(at)
			green.append(at * Transform3D(Basis(Vector3.UP, PI if (i * 3 + j) % 4 < 2 else 0.0), Vector3.ZERO))
	_many(root, "field_tile", beds)
	_many(root, "field_end", ends)
	if sown: Plants.scatter(root, "crop_row", green, 110, true)
	var fence := []
	for i in 7: fence.append(_at(-9.9 + i * 3.3, 0, -9.6))
	_many(root, "rail_fence", fence, 90)
	match id:
		"marez":
			_put(root, "sluice_gate", _at(0, 0, -9.0))
			_strew(root, [["shovel", -2.6, 9.3, .5], ["bucket", -1.5, 9.4, 0], ["wheelbarrow_earth", 4.4, 9.8, 1.1], ["handcart_sacks", -8, 10.2, .3]], 80)
		"farm":
			if state < 10 or not sown:
				_strew(root, [["survey_stakes", -8, 9.2, 0], ["survey_stakes", -3, 9.2, 0], ["survey_stakes", 2, 9.2, 0], ["survey_stakes", 7, 9.2, 0], ["survey_arrow", 1.5, .2, 0, .15], ["survey_arrow", -1.5, .2, 0, .15]], 80)
			_strew(root, [["notice_board", -4.4, 9.7, 0], ["cart_hay", 6.4, 10.6, 1.4], ["rake", 9.2, 9.4, .4], ["barrel_water", -9.6, 9.6, 0], ["sack_grain", -8.8, 9.7, .6]], 80)
		"ditch":
			_strew(root, [["shovel", 2.6, 9.3, .5], ["brick_pile", -7.4, 9.7, .2], ["wheelbarrow", 5.4, 9.8, 1.1]], 80)
	if sown and id != "ditch": _strew(root, [["crop_cabbages", 10.9, -4, PI / 2, .02], ["crop_cabbages", 10.9, -1, PI / 2, .02], ["crop_leeks", 10.9, 2, PI / 2, .02], ["crop_pumpkins", 10.9, 5, PI / 2, .02]], 80)


static func _swamp(root: Node3D, wet: bool, rng: RandomNumberGenerator) -> void:
	_put(root, "swamp_bed", Transform3D.IDENTITY, 170, false)
	_surface(root, EstateSkin.mesh("swamp_water"), "swamp" if wet else "silt", Vector3(0, .135 if wet else .045, 0), 170)
	var sedge := []
	var reeds := []
	var pads := []
	for i in 64:
		var a := rng.randf() * TAU
		var edge := i % 3 != 0
		var d := rng.randf_range(.78, .97) if edge else sqrt(rng.randf()) * .85
		var at := Vector3(cos(a) * d * 15.4, 0, sin(a) * d * 13.6)
		if absf(at.x) < 3.4 and absf(at.z) < 2.6: continue          # where they stand to measure it
		sedge.append(_at(at.x, .0, at.z, rng.randf() * TAU, rng.randf_range(.7, 1.45)))
	for i in 26:
		var a := rng.randf() * TAU
		var d := rng.randf_range(.72, .99)
		var c := Vector2(cos(a) * d * 15.2, sin(a) * d * 13.4)
		if absf(c.x) < 4.4 and absf(c.y) < 4: continue
		for j in 5: reeds.append(_at(c.x + rng.randf_range(-.9, .9), .02, c.y + rng.randf_range(-.8, .8), rng.randf() * TAU, rng.randf_range(.8, 1.25)))
	for i in 26: pads.append(_at(rng.randf_range(-12, 12), .143, rng.randf_range(-10.5, 10.5), rng.randf() * TAU, rng.randf_range(.7, 1.4)))
	Plants.scatter(root, "tussock", sedge, 100)
	Plants.scatter(root, "reedmace", reeds, 100, true)
	if wet:
		_many(root, "lilies", pads, 70, false)
		var green := []
		for i in 44:
			var a := rng.randf() * TAU
			var d := sqrt(rng.randf()) * .93
			green.append(_at(cos(a) * d * 14.6, .139 + .001 * (i % 4), sin(a) * d * 12.8, rng.randf() * TAU, rng.randf_range(.5, 2.0)))
		_many(root, "scum", green, 100, false)
	for q in [[-11.0, -8.6, .55], [9.8, 8.4, .48], [12.4, -3.4, .40]]: Plants.put(root, "DeadTree_1" if q[2] < .5 else "DeadTree_2", _at(q[0], 0, q[1], q[0], q[2]), 130, true)
	_strew(root, [["survey_stakes", -1.5, 1.6, .1, .05], ["survey_arrow", 1.5, .4, 1, .05], ["survey_arrow", -1.5, -.4, 2, .05]], 70)
	if wet:
		var fog := _smoke(Vector3(0, .5, 0), 26, 3.4, 16.0, .13)
		fog.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		fog.emission_box_extents = Vector3(14, .15, 12)
		fog.gravity = Vector3(.004, .002, 0)
		fog.initial_velocity_min = .02
		fog.initial_velocity_max = .08
		fog.visibility_range_end = 90
		root.add_child(fog)


## The drains going in: 0 pegged lines, 2 pipe trenches and the sand columns, 4 the last one down
## and the ground weighted.
static func _drains(root: Node3D, state: int) -> void:
	if state < 1:
		var lines := []
		for i in range(-5, 6):
			for j in 5: lines.append(_at(i * 2.0, 0, -6.4 + j * 3.2, PI / 2))
		_many(root, "survey_stakes", lines, 80, false)
		_strew(root, [["shovel", 3, 9.2, .5], ["pick", 3.6, 9.1, .9], ["wheelbarrow", 5, 9.6, .3], ["brick_pile", -5, 9.6, .3]], 80)
		return
	var trenches := []
	var heads := []
	for i in range(-5, 6):
		for j in 4: trenches.append(_at(i * 2.0, .03, -6.375 + j * 4.25, 0.0 if (i + j) % 2 else PI))
		heads.append(_at(i * 2.0 + .55, .05, 2, i * .7))
	_many(root, "drain_tile", trenches)
	_many(root, "sand_drain", heads, 80)
	_put(root, "pile_driver", _at(.9, .05, -1.6 if state < 4 else 5.0, .4), 130)
	if state < 4: _ghost(root, "sand_drain", _at(0, .06, 0, 0, 1.25), 60)
	_strew(root, [["wheelbarrow_earth", 4.6, 9.5, .3], ["sack_slumped", -2, 9.4, .3], ["sack", -2.8, 9.6, .9], ["shovel", 3, 9.2, .5], ["brick_pile", -5, 9.6, .3]], 80)
	if state >= 4: _many(root, "shield_spoil", [_at(6, .1, -4.2), _at(6, .1, -1.2, PI), _at(-6, .1, -5.0)], 90)


## Tank walls and floor stand about (0, 4), 14 by 6; everything wet is a sheet between them.
## The holding basin: 1 and 2 dug and banked with clay, 4 walled, 10 full.
static func _reservoir(root: Node3D, state: int) -> void:
	if state < 1: return
	if state < 4:
		_put(root, "pit_banks", _at(0, -.28 if state < 2 else 0.0, 0))
		_ghost(root, "basin" if state >= 2 else "pit_banks", Transform3D.IDENTITY)
		_strew(root, [["wheelbarrow_earth", 3.2, -.2, 2.2], ["shovel", -4.4, .4, .4], ["shovel", -5.0, .1, 1.4], ["pick", -3.6, .3, .9], ["stone_pile", 9.4, 2.5, .4], ["ashlar_pile", -9.6, 5, 1.4]], 80)
		if state == 2: _pool(root, "silt", Vector3(0, .09, 4), Vector2(12.4, 4.6))
		return
	_put(root, "basin", Transform3D.IDENTITY)
	_put(root, "sluice_gate", _at(7.0, .02, 4, PI / 2))
	_strew(root, [["barrel_water", -8.3, 1.4, 0], ["bucket", 2.2, .2, 0], ["bucket", 2.6, .35, 1], ["wheelbarrow", -9, 4, .4]], 80)
	if state >= 10:
		_pool(root, "good", Vector3(0, .50, 4), Vector2(13.5, 5.3))
		_fall(root, Vector3(7.42, .40, 4), Vector3.RIGHT, 1.0, .34)
	else: _pool(root, "silt", Vector3(0, .10, 4), Vector2(13.5, 5.3))


## Settling tanks: stone, gravel, sand. 1 built and dry, 2 the sluice opened on dirty water,
## 4 flushed, 10 running clear.
static func _purification(root: Node3D, state: int) -> void:
	if state < 1: return
	_put(root, "basin", Transform3D.IDENTITY)
	_put(root, "filter_beds", Transform3D.IDENTITY)
	_strew(root, [["water_pump", 8.6, 1.6, -.6], ["bench", 5.2, .1, 0], ["bucket", 8.0, .8, 0], ["mug", 5.0, .1, 0, .54], ["shovel", -5.6, .2, .4]], 80)
	if state < 2: return
	for i in 3:
		var clear: bool = state >= 10 or (state >= 4 and i == 2)
		_pool(root, "good" if clear else "silt", Vector3([-4.63, 0.0, 4.63][i], [.53, .46, .39][i], 4), Vector2([4.3, 4.2, 4.3][i], 5.3))
	for step in [[-8.07, 1.60, .34], [-7.57, 1.24, .34], [-7.07, .90, .38]]: _fall(root, Vector3(step[0], step[1] + .02, 4), Vector3.RIGHT, 1.5, step[2])
	for step in [[-8.35, 1.645], [-7.85, 1.285], [-7.35, .945]]: _pool(root, "channel", Vector3(step[0], step[1], 4), Vector2(.55, 1.55), 60)


## The Prona where it is drawn: foul and purple until the works run, then itself again.
static func _prona(root: Node3D, state: int, foul: bool) -> void:
	_put(root, "reach", Transform3D.IDENTITY)
	_put(root, "river_intake", Transform3D.IDENTITY)
	_pool(root, "dyed" if foul else "good", Vector3(0, .36, 4), Vector2(14.0, 6.2))
	_banks(root, 4.0, 6.7, 2.75, 21, foul)
	if state > 0 and state < 10: _strew(root, [["survey_arrow", -1.5, 0, 0], ["survey_arrow", 1.5, 0, 1]], 60)
	if foul: _strew(root, [["barrel", 4.9, .2, 0], ["crate", -5.4, -.2, .4]], 70)


## Reeds and weeds along both banks of a reach about (0, z).
static func _banks(root: Node3D, z: float, half: float, off: float, seed_: int, foul := false) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var reeds := []
	var tufts := []
	var sedge := []
	for i in 46:
		var side := -1.0 if i % 2 else 1.0
		var x := rng.randf_range(-half, half)
		if side < 0 and absf(x) < 2.2: continue
		var at := _at(x, .34, z + side * (off + rng.randf_range(-.15, .25)), rng.randf() * TAU, rng.randf_range(.6, 1.0))
		if i % 5 == 0: sedge.append(at.translated(Vector3(0, -.18, 0)))
		elif i % 3 == 0 and not foul: reeds.append(at)
		else: tufts.append(at.translated(Vector3(0, .1, side * .4)))
	Plants.scatter(root, "reedmace", reeds, 80, true)
	Plants.scatter(root, "wall_weeds", tufts, 60)
	Plants.scatter(root, "tussock", sedge, 80)
	var grass := []
	for i in 260:
		var side := -1.0 if i % 2 else 1.0
		var x := rng.randf_range(-half - .1, half + .1)
		var d := rng.randf_range(2.95, 4.05)
		if side < 0 and absf(x) < 1.9 and d < 4.0 and not foul: continue
		grass.append(_at(x, lerpf(.56, .12, clampf((d - 3.1) / .95, 0, 1)), z + side * d, rng.randf() * TAU, rng.randf_range(.6, 1.25)))
	Plants.scatter(root, "grass_clump", grass, 60)


## The dyers' wharf: six lengths drying behind it, and what runs off going straight into the river.
static func _wharf(root: Node3D, foul: bool) -> void:
	_put(root, "reach", Transform3D.IDENTITY)
	_put(root, "dye_works", Transform3D.IDENTITY)
	_put(root, "dye_rack", _at(0, 0, -3))
	var red := []
	var blue := []
	for i in 6: (red if i % 2 else blue).append(_at(-5 + i * 2.0, 0, -3, PI if i % 3 == 0 else 0.0))
	_many(root, "dye_purple", red)
	_many(root, "dye_blue", blue)
	_pool(root, "dyed", Vector3(0, .36, 4), Vector2(14.0, 6.2))
	_banks(root, 4.0, 6.7, 2.75, 8, true)
	root.add_child(_smoke(Vector3(0, 1.05, -1.9), 12, .5, 4.0, .22))
	_strew(root, [["barrel", -5.9, -1.2, 0], ["barrel", -6.3, -.5, .4], ["crate", 5.8, -1.3, .3], ["handcart", 3.6, -1.6, .2], ["firewood", -2.8, -2.0, .1]], 70)
	if foul: _fall(root, Vector3(1.3, .52, 1.62), Vector3(0, 0, 1), .3, .2, 60)


## The shore of Lake Capua, and the intake the aqueduct drinks from.
static func _tarn(root: Node3D) -> void:
	_put(root, "tarn", Transform3D.IDENTITY)
	_put(root, "headworks", _at(8.6, .02, 1.9, -.9))
	_surface(root, EstateSkin.mesh("tarn_water"), "good", Vector3(0, .34, 0), 170)
	var rng := RandomNumberGenerator.new()
	rng.seed = 12
	var reeds := []
	var sedge := []
	for i in 60:
		var a := rng.randf_range(-.35, PI + .35) if i % 4 else rng.randf() * TAU
		var d := rng.randf_range(.82, .97)
		var x := cos(a) * d * 11.8
		var z := 7.6 + sin(a) * d * 5.5
		if absf(x) < 4 and z < 5: continue
		(sedge if i % 4 == 0 else reeds).append(_at(x, .12 if i % 4 == 0 else .10, z, rng.randf() * TAU, rng.randf_range(.8, 1.3)))
	Plants.scatter(root, "reedmace", reeds, 90, true)
	Plants.scatter(root, "tussock", sedge, 90)
	var grass := []
	for i in 420:
		var a := rng.randf() * TAU
		var d := rng.randf_range(1.01, 1.12)
		var x := cos(a) * d * 12.2
		var z := 7.6 + sin(a) * d * 5.7
		if absf(x) < 2.6 and z < 4: continue
		grass.append(_at(x, lerpf(.46, .10, (d - 1.01) / .11), z, rng.randf() * TAU, rng.randf_range(.7, 1.4)))
	Plants.scatter(root, "grass_clump", grass, 70)
	_strew(root, [["bucket", 1.2, .3, 0], ["bucket", 1.6, .1, 1], ["survey_arrow", 4.4, .2, 0]], 60)


## Two walls of layered rock six metres either side of the way, up to seven high.
static func _quarry(root: Node3D) -> void:
	_put(root, "crag", _at(0, 0, -6.6), 260)
	_put(root, "crag", _at(.4, 0, 6.4, PI), 260)
	_put(root, "quarry_bench", _at(1.2, 0, -5.2), 200)
	_put(root, "crane", _at(-3.4, 0, 2.5, PI / 2), 200)
	_strew(root, [["ashlar_pile", 7.4, -2.4, .1], ["ashlar_pile", 6.4, 2.4, -.15], ["wheelbarrow", -2.6, -2.0, .5], ["ladder", 4.4, 3.4, PI], ["timber_pile", -4.8, -3.2, .1], ["tool_rack", 8.4, -3.4, 0], ["barrel_water", 8.6, 3.0, 0], ["wagon", 10.6, .4, 1.5]], 110)


## The same rock left alone: a narrow gorge, wet, ferny, with cold mist in it.
static func _gorge(root: Node3D) -> void:
	_put(root, "crag", _at(0, 0, -6.2), 260)
	_put(root, "crag", _at(.4, 0, 6.2, PI), 260)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var ferns := []
	var weeds := []
	for i in 54:
		var side := -1.0 if i % 2 else 1.0
		var at := _at(rng.randf_range(-7.4, 7.4), .0, side * rng.randf_range(2.9, 4.3), rng.randf() * TAU, rng.randf_range(.7, 1.3))
		(ferns if i % 3 else weeds).append(at)
	Plants.scatter(root, "Fern_1", ferns, 70)
	Plants.scatter(root, "wall_weeds", weeds, 60)
	for q in [[-4.6, -4.55, 0.0], [3.4, -4.5, 0.0], [-2.6, 4.55, PI], [4.8, 4.5, PI]]: Plants.put(root, "ivy_tall", _at(q[0], .2, q[1], q[2], 1.25), 80)
	Plants.scatter(root, "Rock_Medium_2", [_at(-6.6, -.1, 3.3, .5, .5), _at(5.8, -.1, -3.4, -.2, .42), _at(1.4, -.1, 3.6, 1.4, .3)], 110, true)
	var fog := _smoke(Vector3(0, .5, 0), 14, 3.0, 15.0, .15)
	fog.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	fog.emission_box_extents = Vector3(7, .2, 3.4)
	fog.gravity = Vector3(.006, .003, 0)
	fog.initial_velocity_min = .02
	fog.initial_velocity_max = .10
	fog.visibility_range_end = 80
	root.add_child(fog)


## Ruperlan's laboratory, open to the west: warded lines across the floor until the trap is
## broken (10), a barrier of steel at x 4 until its counterweight is let go (20).
static func _laboratory(root: Node3D, state: int) -> void:
	_put(root, "cave_walls", Transform3D.IDENTITY, 200)
	_put(root, "lab", Transform3D.IDENTITY, 45, false)
	_put(root, "lab_circle", _at(-.4, .085, 0), 45, false)
	var glass := _put(root, "lab_glass", Transform3D.IDENTITY, 45, false)
	if glass:
		var lit := _glow(Color.WHITE, .85)
		lit.set_shader_parameter("own_colour", 1.0)
		glass.material_override = lit
	var plates := []
	for i in 5: plates.append(_at(-4 + i * 2.0, .05, 0))
	_many(root, "trap_plate", plates, 45, false)
	if state < 10:
		var lines := _many(root, "trap_line", plates.map(func(t: Transform3D) -> Transform3D: return t.translated(Vector3(0, .012, 0))), 45, false)
		if lines: lines.material_override = _glow(Color(1.0, .28, .55), 1.5)
	_put(root, "cave_bars", _at(4, .04 if state < 20 else 3.35, 0), 60)
	if state >= 10 and state < 12: _ghost(root, "cave_bars", _at(4.1, .04, 0), 50)
	for z in [-2.97, 2.97]:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(2.4, 1.3, z * .8)
		lamp.light_color = Color("#7dffb0")
		lamp.omni_range = 5.5
		lamp.light_energy = .9
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 30
		lamp.distance_fade_length = 10
		root.add_child(lamp)
	root.add_child(_smoke(Vector3(-3.1, 1.7, 3.75), 6, .22, 3.0, .16))


## A rich viscount's court in Lacona: marble, gilding and wine-red velvet, open on three sides.
static func _court(root: Node3D) -> void:
	_put(root, "lac_floor", Transform3D.IDENTITY, 170)
	_put(root, "lac_wall", Transform3D.IDENTITY, 170)
	_put(root, "lac_roof", Transform3D.IDENTITY, 260)
	_put(root, "lac_goods", Transform3D.IDENTITY, 90)
	var columns := []
	var drapes := []
	for side in [-1, 1]:
		for i in 5: columns.append(_at(side * 5.0, 0, i * 4 - 8, i * PI / 2))
		for i in 4: drapes.append(_at(side * 5.0, 0, i * 4 - 6, 0.0 if side < 0 else PI))
	_many(root, "lac_column", columns, 200)
	_many(root, "lac_drape", drapes, 120)
	for i in 2:
		var glow := OmniLight3D.new()
		glow.position = Vector3(0, 3.0, -5.0 + i * 7.0)
		glow.light_color = Color("#ffc98a")
		glow.omni_range = 8.0
		glow.light_energy = .7
		glow.distance_fade_enabled = true
		glow.distance_fade_begin = 40
		glow.distance_fade_length = 10
		root.add_child(glow)
	_strew(root, [["street_lantern", -8.4, 10.2, 0], ["street_lantern", 8.4, 10.2, 0], ["flower_pot_3", -2.4, 10.4, 0], ["flower_pot_3", 2.4, 10.4, 1]], 90)
