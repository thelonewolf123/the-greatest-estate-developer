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
	"arches": [59, 169, 179, 237, 296, 307, 381, 725, 1115, 1158, 1576, 1587, 1657, 1673, 2138, 2444, 3129, 3648, 3853, 4012, 4119, 4149, 4845, 5065, 5126, 5133, 5333, 5591, 5857, 5911, 5963, 6034, 6062, 6681, 6713, 6873, 6999, 7093, 7217, 7966, 8171, 8554, 8916, 10793, 10933, 11866, 13043],
	"cistern": [1920, 2745, 3202, 5520, 6670, 6765, 7498, 7954, 8297, 8398],
	"lacona": [67, 431, 936, 1221, 2430, 6682, 7455, 8671, 8684, 9333, 9872],
	"ditch": [4543], "farm": [2396, 3359, 321, 656, 812, 2426, 3515, 4239, 4643, 4904, 6800, 7160, 7684, 8092], "radona": [5457, 5516], "cave": [2924, 4154, 12014],
}

## Where the grass gives way, from the site's own middle: [x0, z0, x1, z1].
const BARE := {
	"ice": [[-8.6, -9.5, 8.6, 7.6]], "marez": [[-16.5, -15, 16.5, 15]], "ditch": [[-11.2, -8.8, 11.2, 8.8]],
	"farm": [[-11.2, -8.8, 11.2, 8.8]], "cistern": [[-9, -1, 9, 9]], "filter": [[-14, -.4, 8, 8]],
	"radona": [[-7.4, -.2, 7.4, 8.2]], "dye": [[-7.4, -3.6, 7.4, 8.2]], "capua": [[-13, .6, 13, 14]],
	"arches": [[35, -7, 41, 2.2]], "cave": [[-7.2, -5, 8.6, 5]], "lacona": [[-7, -10, 7, 10], [6, -1.7, 17, 1.7], [-6.2, 9.4, 6.2, 17.8], [-10.2, 11.4, -7, 14.6], [7, 11.4, 10.2, 14.6], [-13.4, -1.6, -9.6, 2], [-12.4, -8.6, -8.6, -4.8]],
}

static var _waters := {}
static var _burning: ShaderMaterial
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
	"race": [Vector3(2.6, 1.1, .9), Vector3(.012, .045, .048), 1.0, Vector2(.1, 1.5)],
	"hint": [Vector3(4.2, 5.0, 2.6), Vector3(.034, .030, .044), .7, Vector2(.05, .11)],
	"tainted": [Vector3(5.8, 10.5, 4.4), Vector3(.070, .020, .054), .65, Vector2(.08, .08)],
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
		m.set_shader_parameter("scum", 0.0 if kind in ["swamp", "silt"] else 1.0)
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
	var novel := Game.mode == "novel"
	var channels := int(Game.Estate.plan("ondol")[1][3]) if novel else 5
	var gap := 1.6/float(channels-1)
	var dug := channels if stage >= 2 else mini(channels,count if novel else ceili(count * 5.0 / 3.0))
	var laid := 6 if stage >= 4 else (count if stage == 3 else 0)
	_put(root, "ondol_frame", Transform3D.IDENTITY, 45, false)
	if laid < 6:
		var chalk := []
		var flues := []
		var heaps := []
		for i in channels:
			(flues if i < dug else chalk).append(_at(-.8 + i * gap, 0, 0, PI if i % 2 else 0.0))
			if i < dug and stage < 3: heaps.append(_at(-.8 + i * gap + .19, .03, -2.0 + i * .9, i * .35))
		_many(root, "ondol_chalk", chalk, 45, false)
		_many(root, "ondol_flue", flues, 45, false)
		_many(root, "ondol_spoil", heaps, 45, false)
		if stage == 1 and dug < channels: _ghost(root, "ondol_flue", _at(-.8 + dug * gap, .012, 0), 40)
	# In the book Lloyd floors it with flat stones; The First Instalment lays boards over thin slabs.
	if Game.mode == "novel": _flags(root, stage, laid)
	else: _boards(root, stage, laid)
	_put(root, "ondol_firebox_lit" if done else "ondol_firebox", _at(1.52, 0, 1.4), 45, false)
	if stage == 4: _ghost(root, "ondol_firebox_lit", _at(1.52, 0, 1.4), 40)
	if not done: return
	_put(root, "ondol_clay" if Game.mode == "novel" else "ondol_seal", Transform3D.IDENTITY, 45, false)
	if novel and Sim.world and Sim.world.flags.estate.district.fault == "ondol": return
	var glow := OmniLight3D.new()
	glow.position = Vector3(.95, .42, 1.4)
	glow.light_color = Color("ff9a48")
	glow.omni_range = 4.5
	glow.light_energy = 1.3
	if novel:
		var life: Dictionary = Sim.world.flags.estate
		glow.light_energy *= float(life.works.get("ondol",{}).get("score",79))/79.0
	root.add_child(glow)
	_fire(root, _at(1.175, .085, 1.4, -PI / 2), Vector2(.33, .34))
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
## A small wood fire: two upright sheets a hand apart in a stove's mouth, looking along `at`'s z.
static func _fire(root: Node3D, at: Transform3D, size: Vector2, far := 40.0) -> void:
	if _burning == null:
		_burning = ShaderMaterial.new()
		_burning.shader = preload("res://assets/shaders/fire.gdshader")
	var sheet := QuadMesh.new()
	sheet.size = size
	sheet.center_offset = Vector3(0, size.y / 2, 0)
	sheet.material = _burning
	for i in 2:
		var node := MeshInstance3D.new()
		node.mesh = sheet
		node.transform = at * Transform3D(Basis.from_scale(Vector3(1.0 - .22 * i, 1.0 - .28 * i, 1)), Vector3(.03 * i, 0, .045 * i))
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = far
		root.add_child(node)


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
	_fell(id, state > 0 or id in ["radona", "cave", "farm", "ditch", "lacona"])
	match id:
		"arches": _arches(root, strokes(estate, job, "span"), strokes(estate, job, "flow"))
		"ice": _icehouse(root, estate, job)
		"cistern": _reservoir(root, strokes(estate, job, "reservoir"))
		"filter": _purification(root, strokes(estate, job, "flow"), estate.done.has("span"))
		"radona": _prona(root, strokes(estate, job, "river"), estate.get("polluted", false))
		"dye": _wharf(root, estate.get("polluted", false) or strokes(estate, job, "river") >= 0)
		"capua": _tarn(root, strokes(estate, job, "reservoir"))
		"lacona": _court(root)


## Ground rectangles (world x/z) where no grass should grow, for Grass.set_clear_rects(list, "works").
static func bare(id: String, _state: int, _estate: Dictionary, at: Vector3) -> Array:
	var list := []
	for r in BARE.get(id, []): list.append(Rect2(at.x + r[0], at.z + r[1], r[2] - r[0], r[3] - r[1]))
	return list


## Three tiers of arches on the line of the plan, 17 metres high: a pier every six metres from
## -30 to 30, a water tower at each end. span: 0 pegs, 1 footings, 2 to 4 the piers rising a third at a
## stroke, 5 the first arches on their centring, 6 the first tier closed and the second begun, done: all
## of it up and the bamboo main going on. flow: the main laid from tower to tower; 1 and on, running.
static func _arches(root: Node3D, span: int, flow: int) -> void:
	const Z := -4.0
	if span < 1:
		var pegs := []
		for i in range(-5, 6): pegs.append(_at(i * 6.0, _ground(root, i * 6.0, Z), Z, .06 * (i % 3)))
		_many(root, "survey_stakes", pegs, 90)
		_strew(root, [["survey_arrow", 3, Z + 1.3, .4], ["survey_arrow", 3, Z - 1.3, 1], ["survey_arrow", -3, Z + 1.3, 2], ["survey_arrow", -3, Z - 1.3, 0], ["ashlar_pile", 11, .4, .3], ["ashlar_pile", 14.5, 1.0, -.2], ["timber_pile", -10, .5, .1], ["wheelbarrow", -7, .8, .8]], 110)
		return
	var full := span >= DONE
	var ends := [_at(-38.05, 0, Z), _at(38.05, 0, Z)]
	if span < 4:
		var stubs := []
		for i in range(-5, 6): stubs.append(_at(i * 6.0, _ground(root, i * 6.0, Z), Z, PI if i % 2 else 0.0))
		_many(root, "aq_stub", stubs, 220)
	if span >= 2:
		var sunk: float = [0.0, 0.0, -2.30, -1.10][span] if span < 4 else 0.0          # what isn't built yet is still in the ground
		var piers := []
		for i in range(-4, 5): piers.append(_at(i * 6.0, sunk, Z, PI if i % 2 else 0.0))
		if not full: _runs(root, "aq_pier", piers, 3, FAR_ARCHES)
		_many(root, "aq_pier_deep", [_at(-30, sunk, Z), _at(30, sunk, Z, PI)], FAR_ARCHES)
	if span >= 4 and not full: _many(root, "aq_tower_low", ends, FAR_ARCHES)
	elif not full: _ghost(root, "aq_pier", _at(0, 0, Z), 90, .5 if span == 1 else 1.1 if span == 2 else 2.3)
	# which of the twelve bays are closed, tier by tier
	const SIDES := [-6, -5, -4, 3, 4, 5]
	var one: Array = [] if full else (range(-6, 6) if span == 6 else (SIDES if span == 5 else []))
	var two: Array = SIDES if span == 6 else []
	if full: _whole(root, Z, flow)
	_runs(root, "aq_arch", one.map(func(i: int) -> Transform3D: return _at(i * 6.0 + 3, 0, Z, PI if i % 2 else 0.0)), 3, FAR_ARCHES)
	_runs(root, "aq_arch2", two.map(func(i: int) -> Transform3D: return _at(i * 6.0 + 3, 0, Z, 0.0 if i % 2 else PI)), 4, FAR_ARCHES)
	if span == 6: _runs(root, "aq_pier2", range(-5, 6).map(func(i: int) -> Transform3D: return _at(i * 6.0, 0, Z, PI if i % 2 else 0.0)), 4, FAR_ARCHES)
	if full:
		_put(root, "aq_outlet", ends[1], 300)
		if flow < 0: _ghost(root, "aq_pipe", _at(-3, 0, Z), 120)
	if flow >= 1:
		_fall(root, Vector3(38.05, -3.72, Z + 2.95), Vector3(0, 0, 1), 1.1, .78)
		_surface(root, _half_round(2.42, .9), "good", Vector3(38.05, -4.5, Z + 2.35), 130)
		_pool(root, "race", Vector3(38.05, -4.82, Z + 9.2), Vector2(.8, 9.0))
	if flow >= DONE: return
	# --- the building yard
	var lifts := []
	var centres := []
	var shores := []
	if span in [2, 3, 4]:
		for i in [-2, 1]: lifts.append(_at(i * 6.0, _ground(root, i * 6.0, Z + 2.2), Z + 2.2))
	if span == 4:
		for i in [-1, 0]: shores.append(_at(i * 6.0 + 3, 0, Z))
		_ghost(root, "aq_centre", _at(3, 3.4, Z))
	if span == 5:
		for i in range(-3, 3):
			centres.append(_at(i * 6.0 + 3, 3.4, Z))
			shores.append(_at(i * 6.0 + 3, 0, Z))
		for i in [-3, 2]:
			for j in 2: lifts.append(_at(i * 6.0 + 3, j * 3.1, Z + 2.25))
		_ghost(root, "aq_arch", _at(3, 0, Z))
	if span == 6:
		for i in range(-3, 3): centres.append(Transform3D(Basis.IDENTITY.scaled(Vector3(1.02, 1.02, .8)), Vector3(i * 6.0 + 3, 9.7, Z)))
		for i in [-3, 2]:
			for j in 4: lifts.append(_at(i * 6.0 + 3, j * 3.1, Z + 2.25))
		_ghost(root, "aq_arch2", _at(3, 0, Z))
	if full:
		for j in 5: lifts.append(_at(-15, j * 3.1, Z + 2.25))
	_many(root, "aq_centre", centres, 260)
	_many(root, "aq_shores", shores, 160)
	_many(root, "aq_stage", lifts, 260)
	if span >= 2 and not full: _put(root, "crane", _at(-9, 0, .75), 260)
	if span >= 2 and not full: _put(root, "crane", _at(15, 0, .75, .12), 260)
	_strew(root, [["ashlar_pile", 10, 1.2, .3], ["ashlar_pile", -14.2, 2.6, -.2], ["stone_pile", -5.6, 1.2, .5], ["timber_pile", 19, 2.2, .1], ["plank_pile", 21.5, 1.4, 1.2], ["wheelbarrow", 6.4, .8, .8], ["carry_stone", 7.6, 0, 1.0], ["carry_stone", -4.8, -.4, .2], ["barrel_water", -12, -.6, 0], ["bucket", -11.3, -.4, 0]], 110)


## The finished aqueduct, three bays at a time. From SWAP metres on a plain likeness stands in for the
## modelled stones; it is their visibility parent, so only one of the two is ever drawn.
const SWAP := 48.0

static func _whole(root: Node3D, z: float, flow: int) -> void:
	for g in 4:
		var bays := []                                # the middles of its three bays, and the piers they stand on
		var piers := []
		for i in range(g * 3 - 6, g * 3 - 2):
			if i < g * 3 - 3: bays.append(_at(i * 6.0 + 3, 0, z, PI if i % 2 else 0.0))
			if absi(i) < 6: piers.append(_at(i * 6.0, 0, z, PI if i % 2 else 0.0))
		var near := [_many(root, "aq_pier", piers.filter(func(t: Transform3D) -> bool: return absf(t.origin.x) < 29), 0), _many(root, "aq_pier2", piers, 0)]
		for id in ["aq_arch", "aq_arch2", "aq_top"]: near.append(_many(root, id, bays, 0))
		if flow >= 0 or g < 3: near.append(_many(root, "aq_pipe", bays, 0))
		_instead(_many(root, "aq_far", bays, FAR_ARCHES), near)
	for e in [-1, 1]:
		var at := _at(38.05 * e, 0, z)
		var near := [_put(root, "aq_tower_low", at, 0), _put(root, "aq_tower_up", at, 0)]
		if e < 0: near.append(_put(root, "aq_foot", at, 0))
		_instead(_put(root, "aq_far_tower", at, FAR_ARCHES), near)


static func _instead(plain: GeometryInstance3D, near: Array, from := SWAP) -> void:
	plain.visibility_range_begin = from
	for node: GeometryInstance3D in near: node.visibility_parent = node.get_path_to(plain)


## The cold store: 10 by 12 metres, its door towards +z. Dug and thrown up; levelled and flagged in
## three strokes; the first course and its drain in three; then the walls and the vault. Sealed: three
## bays packed at a time and the vault coated, the turf roof, moulds of water, and by dawn ice.
static func _icehouse(root: Node3D, estate: Dictionary, job: String) -> void:
	var laid := strokes(estate, job, "footing")
	var sealed := strokes(estate, job, "seal")
	var iced := strokes(estate, job, "friends")
	if laid < 0: return
	const THIRDS := [-4.0, 0.0, 4.0]
	if laid < DONE:
		_put(root, "ice_pit", Transform3D.IDENTITY, 170)
		_put(root, "ice_dirt", Transform3D.IDENTITY, 90, false)
		var floors := []
		for i in mini(laid, 3): floors.append(_at(0, .022, THIRDS[i], PI if i == 1 else 0.0))
		_many(root, "ice_floor", floors, 90, false)
		if laid < 3: _ghost(root, "ice_floor", _at(0, .03, THIRDS[laid]), 60)
		var gutters := []
		for i in clampi(laid - 3, 0, 3):
			gutters.append(_at(0, .034, THIRDS[i], PI if i == 0 else 0.0))
			_put(root, "ice_course_%d" % i, _at(0, -.62, 0), 110)
		_many(root, "ice_gutter", gutters, 50, false)
		if laid in [3, 4, 5]: _ghost(root, "ice_course_%d" % (laid - 3), Transform3D.IDENTITY, 60, .42)
		if laid == 6: _ghost(root, "ice_shell", Transform3D.IDENTITY, 90, .42)
		# Granite comes in as fast as it is used: blocks where the next stroke wants them.
		if laid < 3: _strew(root, [["shovel", -3.6, THIRDS[laid] * .4 + .9, .4, .08], ["pick", -2.2, THIRDS[laid] * .4 - .8, 1.2, .08], ["wheelbarrow_earth", -1.0, THIRDS[laid] * .4 + 1.6, 2.2, .05]], 60)
		else: _strew(root, [["carry_stone", -1.2, -1.6 + (laid - 3) * 1.6, .3, .12], ["carry_stone", 1.3, -1.1 + (laid - 3) * 1.6, 1.2, .12], ["hammer", .8, .5, 1, .13]], 60)
		_strew(root, [["ashlar_pile", 3.4, 9.6, PI/2], ["ashlar_pile", -4.4, 9.3, .2], ["stone_pile", -7.4, 9.4, 1.2], ["wheelbarrow_earth", 1.0, 8.6, .7], ["shovel", -1.8, 8.3, .4]], 90)
		return
	_put(root, "ice_shell", Transform3D.IDENTITY)
	if sealed < 4:
		_put(root, "ice_pit", Transform3D.IDENTITY, 170)
		_put(root, "ice_bare", Transform3D.IDENTITY, 240)
		var coats := []
		for i in clampi(sealed, 0, 3): coats.append(_at(0, 0, [-4.05, 0.0, 3.75][i] - .1, PI if i == 1 else 0.0))
		_many(root, "ice_skin", coats, 200, true)
	else:
		_put(root, "ice_turf", Transform3D.IDENTITY, 240)
		_sod(root)
	# Inside: bays packed between the ribs, both sides of the house.
	var bays := []
	for i in (4 if sealed >= 3 else maxi(sealed, 0) + (1 if sealed > 0 else 0)):
		for side in [-1, 1]: bays.append(_at(side * 4.24, .04, -3.5625 + 2.375 * i, 0.0 if side > 0 else PI))
	_many(root, "ice_daub", bays, 40, false)
	if sealed < 0:
		_strew(root, [["ashlar_pile", 3.4, 9.6, PI/2], ["ladder", 1.9, 4.6, PI], ["bucket", 1.4, 4.4, 0, .05]], 60)
		return
	if sealed < 3:
		_ghost(root, "ice_daub", _at(-4.2, .04, -3.5625 + 2.375 * (sealed + (1 if sealed > 0 else 0)), PI), 30)
		var bales := []
		for i in (3 - sealed) * 2: bales.append(_at(-1.55 + .04 * (i % 3), .06 + .42 * (i % 2), 1.9 + .98 * ((i - i % 2) / 2.0), .1 * (i % 3) + PI / 2))
		_many(root, "ice_bale", bales, 40, false)
		_put(root, "ice_tools", Transform3D.IDENTITY, 40, false)
	if sealed == 3: _put(root, "sod_stack", _at(-.9, .06, -1.0, .5), 40, false)
	if sealed < 4: _strew(root, [["ashlar_pile", 3.4, 9.6, PI/2], ["wheelbarrow_earth", -1.4, 8.4, .7], ["sack_grain", -2.6, 8.8, .3], ["bucket", 1.9, 8.2, 0], ["scaffold", -9.4, -1.5, PI/2]], 90)
	else: _strew(root, [["handcart", 6.4, 8.4, .5], ["bucket", 2.5, 7.0, 0], ["hay_bale", -3.6, 7.3, .2], ["hay_bale", -4.8, 7.5, .1], ["street_lantern", 2.7, 7.3, PI]], 90)
	var full := iced >= 1
	_put(root, "ice_bins_full" if full else "ice_bins", Transform3D.IDENTITY, 40, false)
	if not full: _trays(root, sealed >= DONE)
	if not full: return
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


## Granite trays standing in the bins, one and two deep; once Hamang and Ppodong have been, full.
static func _trays(root: Node3D, wet: bool) -> void:
	var places := []
	var tops := []
	for side in [-1, 1]:
		for i in 7:
			var deep := 1 if i % 3 else 2
			for j in deep: places.append(_at(side * 3.38 + .02 * ((i * 5 + j) % 5 - 2), .47 + j * .325, -3.5 + i * 1.14 + .02 * ((i + j * 3) % 5 - 2), PI / 2 + .04 * ((i * 3 + j) % 3 - 1)))
			tops.append(places[-1])
	_many(root, "ice_tray", places, 40, false)
	if wet:
		var water := _many(root, "ice_tray_top", tops, 40, false)
		if water: water.material_override = _water("good")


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


## The holding basin, about (0, 4), 14 by 6: 0 pegged out, 1 to 3 dug a third deeper at each stroke,
## 4 lined with stone, 5 the water on its way in a hippopotamus, done: full to the brim.
static func _reservoir(root: Node3D, n: int) -> void:
	if n < 0: return
	if n < 4:
		if n == 0:
			_many(root, "survey_stakes", [_at(-5.2, 0, 1.4), _at(5.2, 0, 1.4), _at(-5.2, 0, 7.0), _at(5.2, 0, 7.0)], 80)
			_ghost(root, "cist_dig", Transform3D(Basis.IDENTITY.scaled(Vector3(1, .30, 1)), Vector3(0, .03, 0)), 70)
		else: _put(root, "cist_dig", Transform3D(Basis.IDENTITY.scaled(Vector3(1, [0.0, .36, .68, 1.0][n], 1)), Vector3.ZERO), 130)
		if n in [1, 2]: _ghost(root, "cist_dig", Transform3D(Basis.IDENTITY.scaled(Vector3(1, [0.0, .68, 1.0][n], 1)), Vector3(0, .01, 0)), 60)
		if n == 3:
			_pool(root, "silt", Vector3(1.6, -1.10, 4.2), Vector2(9.0, 2.6))
			_ghost(root, "cist_basin", Transform3D.IDENTITY)
		_strew(root, [["wheelbarrow_earth", -2.4, .4, 2.6], ["shovel", -5.6, .9, .4], ["shovel", -3.3, 1.1, 1.4], ["pick", -5.9, -.4, .9], ["stone_pile", 9.6, -.6, .4], ["ashlar_pile", 3.4, -1.9, .1], ["ashlar_pile", -9.9, 0.6, 1.4]], 80)
		return
	_put(root, "cist_basin", Transform3D.IDENTITY, 130)
	_put(root, "sluice_gate", _at(7.0, .02, 4, PI / 2))
	_strew(root, [["barrel_water", -8.3, 1.4, 0], ["bucket", 2.2, .2, 0], ["bucket", 2.6, .35, 1], ["wheelbarrow", -9, 4, .4]], 80)
	if n >= DONE:
		_pool(root, "good", Vector3(0, .50, 4), Vector2(13.5, 5.3))
		_fall(root, Vector3(7.42, .40, 4), Vector3.RIGHT, 1.0, .34)
		_strew(root, [["bucket", 3.4, .3, .4], ["trough", 5.4, -.2, .1]], 60)
	else:
		_pool(root, "silt", Vector3(0, -1.03, 4), Vector2(13.5, 5.3))
		if n == 5: _ghost(root, "ghost_water", _at(0, .50, 4), 60)


## Settling tanks: stone, gravel, sand, by the main that comes down from the lake. 0 built and dry, the
## gate shut; 1 it is wound up and brown water pours through; 2 flushed clear; done: the spout runs.
static func _purification(root: Node3D, n: int, built: bool) -> void:
	if n < 0 and not built: return
	_put(root, "basin", Transform3D.IDENTITY)
	_put(root, "filter_beds", Transform3D.IDENTITY)
	var gate := _at(-3.0, 0, .84)
	_put(root, "valve_gate", gate, 110)
	_put(root, "valve_paddle", gate.translated(Vector3(0, 1.40 if n >= 1 else .72, 0)), 80)
	var spout := _at(3.0, 0, 1.0)
	_put(root, "drink_spout", spout, 90)
	_put(root, "tin_cup", _at(3.17, 1.58, .98, .6) if n >= DONE else _at(3.28, .84, .74, 1.2), 25, false)
	_strew(root, [["water_pump", 8.6, 1.6, -.6], ["bench", 6.2, .1, 0], ["bucket", 5.0, .3, 0], ["shovel", -5.6, -.6, .4]], 80)
	if n == 0: _ghost(root, "valve_paddle", gate.translated(Vector3(0, 1.40, 0)), 40)
	if n < 1: return
	for i in 3: _pool(root, "good" if n >= 2 else "silt", Vector3([-4.63, 0.0, 4.63][i], [.53, .46, .39][i], 4), Vector2([4.3, 4.2, 4.3][i], 5.3))
	_fall(root, Vector3(-3.0, 1.02, 1.32), Vector3.BACK, .74, .46)
	for step in [[-8.07, 1.60, .34], [-7.57, 1.24, .34], [-7.07, .90, .38]]: _fall(root, Vector3(step[0], step[1] + .02, 4), Vector3.RIGHT, 1.5, step[2])
	for step in [[-8.35, 1.645], [-7.85, 1.285], [-7.35, .945]]: _pool(root, "channel", Vector3(step[0], step[1], 4), Vector2(.55, 1.55), 60)
	if n == 2: _ghost(root, "tin_cup", _at(3.0, .72, .54, .6), 20)
	if n >= DONE:
		_fall(root, Vector3(3.0, 1.03, .57), Vector3.FORWARD, .045, .36, 40)
		_pool(root, "good", Vector3(3.0, .675, .70), Vector2(.62, .34), 40)


## The Prona where it is drawn. The sheep know first: 0 they stand off it, 1 they are given clean water
## in a trough and the river is plainly wrong, done: what comes down from Lacona lies on the bank.
static func _prona(root: Node3D, n: int, foul: bool) -> void:
	_put(root, "reach", Transform3D.IDENTITY)
	_put(root, "river_intake", Transform3D.IDENTITY)
	var bad := foul or n >= 0 and n < DONE
	_pool(root, "dyed" if foul else "tainted" if n == 1 else "hint" if n == 0 else "good", Vector3(0, .36, 4), Vector2(14.0, 6.2))
	_banks(root, 4.0, 6.7, 2.75, 21, bad)
	if n == 0:
		_many(root, "sheep", [_at(-2.9, 0, .9, 2.6), _at(-.5, 0, 1.25, 2.9), _at(-3.4, 0, -2.3, 1.2), _at(-3.9, 0, -.7, .6), _at(.5, 0, -1.2, 4.0)], 70, true)
		_ghost(root, "trough", _at(-1.7, 0, -1.9, .1), 40)
	if n >= 1 and bad:
		_strew(root, [["trough", -1.7, -1.95, .1], ["bucket", -.6, -1.7, .4]], 60)
		_many(root, "sheep_down", [_at(-2.2, 0, -1.18, PI - .1), _at(-1.4, 0, -1.12, PI + .15), _at(-1.9, 0, -2.78, .1)], 70, true)
		_many(root, "sheep", [_at(-3.6, 0, -2.2, 1.9), _at(-.4, 0, -2.9, .3)], 70, true)
	if bad and n != 0:
		var rafts := []
		for i in 9 if foul else 4: rafts.append(_at(-5.6 + i * 1.33, .372, 3.0 + 1.2 * sin(i * 2.3), i * .9, .55 + .35 * absf(sin(i * 1.7))))
		_many(root, "pulp", rafts, 60, false)
	if foul:
		_put(root, "cask_leak", _at(3.1, .02, .1), 60)
		_strew(root, [["barrel", 4.9, .2, 0], ["crate", -5.4, -.2, .4]], 70)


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
	_fire(root, _at(0, .15, -1.24), Vector2(.40, .30))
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
static func _tarn(root: Node3D, drawn: int) -> void:
	_put(root, "tarn", Transform3D.IDENTITY)
	_put(root, "headworks", _at(8.6, .02, 1.9, -.9))
	_surface(root, EstateSkin.mesh("tarn_water"), "good", Vector3(0, .13 if drawn == 5 else .34, 0), 170)              # Hamang has just been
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
	_grounds(root)


## The viscount's garden: a balustrade all round with a gate on the road, a fountain between flower beds before the
## front, hedges at the back, his tents and his coach. (asset-src/realism/court.py)
static func _grounds(root: Node3D) -> void:
	var here: Vector3 = Game.world.place_position("lacona")
	var on := func(x: float, z: float, yaw := 0.0) -> Transform3D: return _at(x, Game.height_at(here.x + x, here.z + z) - here.y, z, yaw)
	const MIDDLE := Vector2(0, 2.4)
	const RING := 17.8
	var rails := []
	var n := 45
	for i in n:                                      # the gate takes the place of three
		var a := TAU * (i + .5) / n
		var p := MIDDLE + Vector2(cos(a), sin(a)) * RING
		if p.x > 0 and absf(p.y) < 3.9: continue
		rails.append(on.call(p.x, p.y, -a - PI / 2).scaled_local(Vector3(TAU * RING / n / 2.4, 1, 1)))
	_runs(root, "lac_rail", rails, 11, 150)
	_put(root, "lac_gate", on.call(17.5, 0, PI / 2), 190)
	_many(root, "lac_standard", [on.call(18.6, -5.4, PI / 2), on.call(18.6, 5.4, PI / 2), on.call(-6.9, 9.7, 0.0), on.call(6.9, 9.7, 0.0)], 190)
	_put(root, "lac_path", _at(11.5, .01, 0), 120, false)
	_put(root, "lac_paving", _at(0, .012, 13.6), 130, false)
	_put(root, "lac_fountain", _at(0, .02, 13.8), 150)
	var beds := [on.call(-8.6, 13.0), on.call(8.6, 13.0, PI), on.call(-12.6, 9.6, .5), on.call(12.6, 9.6, -.5)]
	_many(root, "lac_bed", beds, 110)
	Plants.scatter(root, "box_bed", beds, 110, true)
	_many(root, "lac_urn", [on.call(-3.3, 10.1), on.call(3.3, 10.1), on.call(15.6, -3.1), on.call(15.6, 3.1), on.call(6.9, -1.9), on.call(6.9, 1.9)], 110)
	var cones := []
	for x in [9.0, 11.6, 14.0]: for s in [-1, 1]: cones.append(on.call(x, s * 2.4, x))
	for x in [-5.6, 5.6]: cones.append(on.call(x, 17.0, x))
	_many(root, "lac_cone", cones, 100)
	Plants.scatter(root, "box_cone", cones.map(func(t: Transform3D) -> Transform3D: return t.translated_local(Vector3(0, .48, 0))), 100, true)
	var hedges := []
	for i in 13:
		var a := deg_to_rad(lerpf(128, 296, i / 12.0))
		var p := MIDDLE + Vector2(cos(a), sin(a)) * (RING - 1.5)
		hedges.append(on.call(p.x, p.y, -a - PI / 2).scaled_local(Vector3(1.28, 1.15, 1)))
	Plants.scatter(root, "box_hedge", hedges, 110, true)
	_many(root, "lac_tent", [on.call(-11.4, .2, 1.45), on.call(-10.4, -6.6, .95)], 160)
	_put(root, "lac_coach", on.call(11.0, -7.6, 2.5), 130)
	_strew(root, [["street_lantern", -4.6, 10.0, 0], ["street_lantern", 4.6, 10.0, 0], ["stone_bench", -5.6, 13.6, PI / 2], ["stone_bench", 5.6, 13.6, -PI / 2], ["hitching_post", 13.4, -5.0, .4], ["trough", 14.6, -6.6, 1.2], ["bucket", 13.6, -7.2, 0],
		["hay_bale", 12.8, -10.4, .5], ["trunk_stack", 7.4, -10.8, .3], ["crate", 8.9, -11.2, .1], ["barrel", -8.4, -9.2, 0], ["keg", -7.6, -9.9, .6], ["crate", -8.9, -3.4, .5], ["basket_bread", -9.3, 2.9, 0], ["rolled_rug", -8.0, -11.4, .2], ["flower_pot_3", -5.9, 3.0, 0], ["flower_pot_3", -5.9, -3.0, 1]], 90)
