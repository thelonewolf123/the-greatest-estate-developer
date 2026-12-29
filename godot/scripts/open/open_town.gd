class_name OpenTown
extends Node3D
## What the estate looks like: mud or paving, dark or lit lanterns, boarded or
## mended houses, the floor at the Copper Stag, the bridge, Farside. Everything
## is rebuilt from Game.state.open, so a reload shows exactly what was built.

const STAG := Vector3(-48, 6, 2)
const STREET := Rect2(-53, 16, 10, 76)            ## x, z, w, d of Market Street
const BRIDGE_Z := 60.0
const BANK_E := -166.0
const BANK_W := -224.0
const RAMP := 13.0
const FLOOD := 2.6

const OAK := Color("936039")
const DARK := Color("493028")
const STONE := Color("958c80")
const PALE := Color("b9b0a0")
const LIME := Color("eedab6")

static var _box: BoxMesh
static var _prism: PrismMesh

var frontera: Node
var signature := ""
var ghost_design := {}            ## a drawing on the board, shown as a pale outline on site
var _roots := {}
var _base_water := -1.2
var _bridge_body: StaticBody3D
var _hidden := false
var _water: Node3D


func _ready() -> void:
	name = "OpenTown"
	add_to_group("open_town")
	frontera = Game.world.get_node("Frontera")
	frontera.crowd = false
	_base_water = Game.world.water_level
	_water = Game.world.get_node("Water")
	_clear_path()
	_well(Vector3(30, 6, 29))
	_farside()
	_shabby()
	refresh()


func _exit_tree() -> void:
	if is_instance_valid(Game.world):
		Game.world.water_level = _base_water


func state() -> Dictionary:
	return Game.state.open


# --- boxes --------------------------------------------------------------------

## Draws [transform, colour] boxes (or prisms) in one multimesh.
static func boxes(root: Node3D, list: Array, prism := false, alpha := 1.0, range_end := 260.0) -> MultiMeshInstance3D:
	if list.is_empty():
		return null
	var mesh: PrimitiveMesh = PrismMesh.new() if prism else BoxMesh.new()
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = .86
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(1, 1, 1, alpha)
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mesh.material = m
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i][0])
		mm.set_instance_color(i, list[i][1])
	var view := MultiMeshInstance3D.new()
	view.multimesh = mm
	view.visibility_range_end = range_end
	if alpha < 1.0:
		view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(view)
	return view


static func b(at: Vector3, size: Vector3, c: Color, yaw := 0.0, pitch := 0.0, roll := 0.0) -> Array:
	return [Transform3D(Basis.from_euler(Vector3(pitch, yaw, roll)).scaled_local(size), at), c]


static func solid(root: Node, at: Vector3, size: Vector3, roll := 0.0) -> void:
	var body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	col.shape = shape
	body.add_child(col)
	body.position = at
	body.rotation.z = roll
	root.add_child(body)


## A fresh child root for one part of the town; the old one is dropped.
func _root(id: String) -> Node3D:
	if _roots.has(id) and is_instance_valid(_roots[id]):
		_roots[id].queue_free()
	var n := Node3D.new()
	n.name = id
	add_child(n)
	_roots[id] = n
	return n


# --- refresh --------------------------------------------------------------------

func refresh(force := false) -> void:
	var s := state()
	var w: Dictionary = s.works
	var sig := "%s|%s|%s|%d|%d|%s" % [_sig("floor"), _sig("street"), _sig("bridge"), s.lamps, s.houses, s.flags.has("well_fixed")]
	if sig == signature and not force:
		return
	var old := signature.split("|")
	var new := sig.split("|")
	signature = sig
	if force or old.size() < 6 or old[0] != new[0]: _draw_floor()
	if force or old.size() < 6 or old[1] != new[1]: _draw_street()
	if force or old.size() < 6 or old[2] != new[2]: _draw_bridge()
	for i in frontera.street_lamps.size():
		frontera.street_lamps[i].visible = i < int(s.lamps)
	_mend()


func _sig(work: String) -> String:
	var w: Dictionary = state().works[work]
	return "%s/%d/%s/%s" % [w.st, int(OpenRules.fraction(state(), work) * 40.0), str(w.design), str(state().flags.get("lit", false)) if work == "floor" else ""]


func _process(delta: float) -> void:
	var s := state()
	refresh()
	# Mud dries slowly, the river rises slowly.
	var raining := Sim.world != null and WeatherSystem.raining(Sim.world)
	for i in frontera.street_mats.size():
		var m: ShaderMaterial = frontera.street_mats[i]
		var wet: float = m.get_shader_parameter("wet") if m.get_shader_parameter("wet") != null else 0.0
		m.set_shader_parameter("wet", move_toward(wet, 1.0 if raining else 0.25, delta * .05))
	var level := _base_water + float(s.river) * FLOOD
	Game.world.water_level = move_toward(Game.world.water_level, level, delta * .12)
	_water.position.y = Game.world.water_level


## How much the ground under a point slows Lloyd: 1 on paving, less in mud.
func footing(p: Vector3) -> float:
	if p.x < -84 or p.x > 84 or p.z > 90 or p.z < -120 or p.y > 7.0:
		return 1.0
	var paved: bool = state().works.street.st == "done"
	if STREET.has_point(Vector2(p.x, p.z)):
		if paved: return 1.12
		var raining := WeatherSystem.raining(Sim.world)
		var f := OpenRules.fraction(state(), "street")
		return lerpf(.62 if raining else .74, 1.0, f)
	for r in Game.world.meta.streets:
		if absf(p.x - r[0]) < r[2] * .5 and absf(p.z - r[1]) < r[3] * .5:
			return .84 if WeatherSystem.raining(Sim.world) else .92
	return 1.0


# --- the Copper Stag --------------------------------------------------------------

func _draw_floor() -> void:
	var root := _root("Floor")
	var w: Dictionary = state().works.floor
	if w.st == "none" or w.st == "open":
		return
	root.position = STAG
	var f := OpenRules.fraction(state(), "floor")
	var done: bool = w.st == "done"
	var n: int = [3, 4, 5][int(w.design.get("spacing", 1))]
	var slab: float = [.03, .05, .08][int(w.design.get("slab", 1))]
	var list := []
	list.append(b(Vector3(0, .035, 0), Vector3(2.16, .024, 5.7), Color("8a5534")))
	var dug := clampi(ceili(f / .36 * n), 0, n)
	for i in n:
		var x := (i - (n - 1) * .5) * (1.9 / n)
		if i < dug or done:
			list.append(b(Vector3(x, .05, 0), Vector3(.2, .03, 5.6), Color("2e1c17")))
			if f < .7: list.append(b(Vector3(x + .16, .07, -2.0 + i * .9), Vector3(.12, .07, .4), Color("9a5d3a")))
		else:
			list.append(b(Vector3(x, .052, 0), Vector3(.04, .02, 5.6), Color("fce197")))
	var rows := 8
	var laid := rows if done else clampi(floori((f - .36) / .5 * rows), 0, rows)
	for r in laid:
		for c in 3:
			var shade := STONE.lerp(PALE, fposmod(r * .37 + c * .61, 1.0))
			list.append(b(Vector3(-.7 + c * .7, .06 + slab * .5, -2.45 + r * .7), Vector3(.67, slab, .67), shade))
	for i in 4:
		if f > .1 * i: list.append(b(Vector3(1.55, .1 + i * .135, 1.5), Vector3(.5, .125, [1.1, 1.8][int(w.design.get("firebox", 0))]), Color("ac7448")))
	if f > .5: list.append(b(Vector3(1.55, .95, .7), Vector3(.3, 1.5, .3), Color("7a5a48")))
	if f < .86:
		for i in roundi((1.0 - f) * 10):
			list.append(b(Vector3(-1.75 + (i % 2) * .34, .1 + (i / 2) * .12, 3.2), Vector3(.32, .11, .5), STONE))
	boxes(root, list, false, 1.0, 60)
	if done and state().flags.get("lit", false):
		var glow := OmniLight3D.new()
		glow.position = Vector3(0, .8, 0)
		glow.light_color = Color("ff9a48")
		glow.omni_range = 6.5
		glow.light_energy = {"poor": .6, "fair": 1.5, "good": 2.0, "fine": 2.6}[w.grade]
		root.add_child(glow)
		var m := boxes(root, [b(Vector3(1.29, .2, 1.5), Vector3(.03, .2, .4), Color("ff8a2a"))], false, 1.0, 60)
		(m.multimesh.mesh as BoxMesh).material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		root.add_child(smoke(Vector3(1.55, 12.4, -5.6) if w.grade != "poor" else Vector3(0, .3, 0), 18, 1.0 if w.grade != "poor" else .7))


static func smoke(at: Vector3, amount := 14, size := 1.0) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.position = at
	p.amount = amount
	p.lifetime = 4.5
	p.direction = Vector3.UP
	p.spread = 10
	p.initial_velocity_min = .4
	p.initial_velocity_max = .9
	p.gravity = Vector3(.12, .2, 0)
	p.scale_amount_min = .5 * size
	p.scale_amount_max = 1.4 * size
	var puff := SphereMesh.new()
	puff.radius = .3
	puff.height = .6
	puff.radial_segments = 8
	puff.rings = 4
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(.78, .75, .72, .28)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	puff.material = m
	p.mesh = puff
	p.visibility_range_end = 160
	return p


# --- Market Street ------------------------------------------------------------------

func _draw_street() -> void:
	var root := _root("Street")
	var w: Dictionary = state().works.street
	var f := OpenRules.fraction(state(), "street")
	var m0: ShaderMaterial = frontera.street_mats[0]
	frontera.street_mats[1].set_shader_parameter("mud", .72)
	m0.set_shader_parameter("mud", 1.0)
	if w.st in ["none", "open"]:
		_ruts(root)
		return
	var width: float = [4.0, 6.0, 8.0][int(w.design.get("width", 1))]
	var surf := int(w.design.get("surface", 1))
	var drain := int(w.design.get("drain", 0))
	var total := 72.0
	var south := 90.0
	var list := []
	# Laid from the gate towards the square: base first, then the surface.
	var base_to := total * clampf(f / .55, 0, 1)
	var top_to := total * clampf((f - .3) / .7, 0, 1)
	var z := 0.0
	while z < base_to:
		list.append(b(Vector3(-48, 6.02, south - z - 1.0), Vector3(width, .05, 2.0), Color("8d8372") if int(w.design.get("base", 0)) else Color("6b5238")))
		z += 2.0
	z = 0.0
	var row := 0
	while z < top_to:
		if surf == 0:
			list.append(b(Vector3(-48, 6.055, south - z - .5), Vector3(width, .04, 1.0), Color("a89a80").lerp(Color("978a72"), row % 2)))
			z += 1.0
		else:
			var step := .62 if surf == 1 else 1.1
			var cols := ceili(width / (step * 1.15))
			for c in cols:
				var u := (c + .5 + (.25 if row % 2 else -.25)) / cols - .5
				if absf(u) > .5: continue
				var tone := Color("8f877b").lerp(Color("b4aa99"), fposmod(sin(row * 12.9 + c * 78.2) * 43.7, 1.0)) if surf == 1 else Color("b7ad9b").lerp(Color("cdc3b0"), fposmod(sin(row * 7.1 + c * 3.3) * 91.7, 1.0))
				var crown := .05 * (1.0 - absf(u) * 2.0) if drain == 2 else 0.0
				list.append(b(Vector3(-48 + u * width, 6.05 + crown, south - z - step * .5), Vector3(width / cols * .94, .07, step * .93), tone))
			z += step
		row += 1
	for side in ([] if drain == 0 else [1] if drain == 1 else [-1, 1]):
		var zz := 0.0
		while zz < top_to:
			var x: float = -48 + side * (width * .5 + .32)
			list.append(b(Vector3(x, 6.02, south - zz - 1), Vector3(.4, .04, 2), Color("3c3a37")))
			list.append(b(Vector3(x + side * .27, 6.07, south - zz - 1), Vector3(.14, .14, 1.96), PALE))
			zz += 2.0
	if w.st == "building":
		for i in 5:
			list.append(b(Vector3(-52.4, 6.2 + (i / 3) * .28, 84 - top_to - (i % 3) * .7), Vector3(.8, .28, .6), STONE))
		list.append(b(Vector3(-43.8, 6.25, 84 - top_to), Vector3(1.4, .5, 1.2), Color("9c8f78")))
		_ruts(root, maxf(0, south - base_to))
	else:
		m0.set_shader_parameter("mud", .12 if w.grade != "poor" else .55)
		for i in 8:
			for side in [-1, 1]:
				list.append(b(Vector3(-48 + side * (width * .5 + .75), 6.35, 30 + i * 7.4), Vector3(.5, .5, .5), DARK))
				list.append(b(Vector3(-48 + side * (width * .5 + .75), 6.72, 30 + i * 7.4), Vector3(.42, .3, .42), Color("5d8a45") if i % 2 else Color("b5553c")))
	boxes(root, list, false, 1.0, 130)


func _ruts(root: Node3D, to_z := 90.0) -> void:
	var list := []
	var z := 18.0
	while z < to_z:
		var wob := sin(z * .21) * .35
		for x in [-1.7, -.1, 1.4]:
			list.append(b(Vector3(-48 + x + wob, 6.012, z), Vector3(.26, .012, 2.02), Color("2f2015"), sin(z * .5) * .05))
			list.append(b(Vector3(-48 + x + wob + .24, 6.03, z), Vector3(.2, .05, 2.0), Color("5b4027"), sin(z * .5) * .05))
		z += 2.0
	boxes(root, list, false, 1.0, 90)


# --- the bridge -----------------------------------------------------------------------

static func deck_level(design: Dictionary) -> float:
	return -1.2 + float(OpenWorks.DECK[int(design.get("height", 0))])


## Deck height along the bridge: from the bank down (or up) to the middle.
static func deck_y(x: float, design: Dictionary) -> float:
	var mid := deck_level(design)
	var east := 6.0
	var west := 5.7
	var te := smoothstep(0.0, 1.0, clampf((BANK_E - x) / RAMP, 0, 1))
	var tw := smoothstep(0.0, 1.0, clampf((x - BANK_W) / RAMP, 0, 1))
	return lerpf(east, mid, te) if x > (BANK_E + BANK_W) * .5 else lerpf(west, mid, tw)


## Ground height for people: the deck when they are on the bridge.
func surface(x: float, z: float) -> float:
	var w: Dictionary = state().works.bridge
	if w.st == "done" and x < BANK_E + 1 and x > BANK_W - 1 and absf(z - BRIDGE_Z) < 2.6:
		return maxf(Game.height_at(x, z), deck_y(x, w.design) + .1)
	return Game.height_at(x, z)


func show_ghost(design: Dictionary) -> void:
	ghost_design = design
	_draw_bridge()


func _draw_bridge() -> void:
	var root := _root("Bridge")
	var w: Dictionary = state().works.bridge
	_old_piles(root)
	if w.st in ["none", "open"]:
		if not ghost_design.is_empty():
			boxes(root, bridge_parts(ghost_design, 1.0), false, .35)
		_bridge_nav(false)
		return
	var f := OpenRules.fraction(state(), "bridge")
	var parts := bridge_parts(w.design, f)
	if w.st == "broken":
		parts = parts.filter(func(p): return absf(p[0].origin.x - (BANK_E + BANK_W) * .5) > 13.0)
	boxes(root, parts)
	if w.st == "building":
		boxes(root, bridge_parts(w.design, 1.0), false, .12)
		var pile := []
		for i in 9: pile.append(b(Vector3(-156, 6.9 + (i / 3) * .3, 66 + (i % 3) * .34), Vector3(4.2, .28, .3), OAK))
		for i in 8: pile.append(b(Vector3(-155 + (i % 4) * .8, 6.9 + (i / 4) * .5, 53), Vector3(.7, .5, .7), STONE))
		boxes(root, pile)
	if w.st in ["done", "building"] and f > .75:
		_deck_solid(root, w.design, 1.0 if w.st == "done" else (f - .55) / .45)
	_bridge_nav(w.st == "done")


## Every piece of the bridge in building order, cut off at fraction f.
static func bridge_parts(d: Dictionary, f: float) -> Array:
	var n: int = OpenWorks.PIERS[int(d.get("piers", 1))]
	var build := int(d.get("build", 0))
	var width: float = [2.0, 3.0, 5.0][int(d.get("width", 1))]
	var out := []
	var span := OpenWorks.SPAN / float(n + 1)
	var mid := deck_level(d)
	var z := BRIDGE_Z
	# Abutments.
	for side in [[BANK_E + 1, 6.0], [BANK_W - 1, 5.7]]:
		for i in 4:
			out.append(b(Vector3(side[0], side[1] - .4 - i * .8, z), Vector3(3.4, .78, width + 1.4), STONE.lerp(PALE, (i % 2) * .5)))
	# Piers, bottom up.
	for i in n:
		var x := BANK_E - span * (i + 1)
		var bed := -6.0
		if int(d.get("footing", 0)) == 1:
			for k in 6: out.append(b(Vector3(x + ((k % 3) - 1) * .7, bed - .2, z + ((k / 3) * 2 - 1) * width * .3), Vector3(.28, 2.4, .28), DARK))
		if int(d.get("footing", 0)) == 2: out.append(b(Vector3(x, bed - .3, z), Vector3(3.4, 1.2, width + 2.0), STONE))
		var top := deck_y(x, d) - (.35 if build != 2 else 1.1)
		var y := bed
		var r := 0
		while y < top:
			var h := minf(.7, top - y)
			out.append(b(Vector3(x, y + h * .5, z), Vector3(1.7 - .02 * r, h * .97, width + .7), STONE.lerp(PALE, fposmod(r * .43 + i * .2, 1.0))))
			if int(d.get("nose", 0)) == 1:
				for s in [-1, 1]: out.append(b(Vector3(x, y + h * .5, z + s * (width * .5 + .35)), Vector3(1.15, h * .97, 1.15), STONE, PI / 4))
			y += .7
			r += 1
	# Deck, bank to bank.
	var step := .5 if build != 2 else .8
	var count := ceili((BANK_E - BANK_W) / step)
	for i in count:
		var x := BANK_E - (i + .5) * step
		var y := deck_y(x, d)
		var next := deck_y(x - step, d)
		var pitch := atan2(y - next, step)
		if build == 2:
			var u := fposmod((BANK_E - x) / span, 1.0)
			var arch := sin(u * PI) * minf(2.2, span * .16)
			out.append(b(Vector3(x, y - .1, z), Vector3(step * 1.04, .5, width), PALE.lerp(STONE, (i % 3) * .3), 0, 0, pitch))
			out.append(b(Vector3(x, y - 1.5 + arch * .5, z), Vector3(step * 1.02, maxf(.4, 2.4 - arch), width * .96), STONE))
			for s in [-1, 1]: out.append(b(Vector3(x, y + .5, z + s * (width * .5 + .1)), Vector3(step * 1.04, .8, .28), PALE, 0, 0, pitch))
		else:
			out.append(b(Vector3(x, y, z), Vector3(step * .93, .12, width), OAK.lerp(Color("7d5230"), fposmod(sin(i * 12.98) * 437.5, 1.0)), 0, 0, pitch))
			if i % 2 == 0:
				for s in [-1, 1]: out.append(b(Vector3(x, y - .24, z + s * width * .36), Vector3(step * 2.05, .36, .26), DARK, 0, 0, pitch))
			if i % 4 == 0:
				for s in [-1, 1]:
					out.append(b(Vector3(x, y + .5, z + s * width * .49), Vector3(.12, 1.0, .12), DARK))
					out.append(b(Vector3(x - step * 1.5, y + .95 + (next - y) * 1.5, z + s * width * .49), Vector3(step * 4.1, .1, .1), OAK, 0, 0, pitch))
					if build == 1:
						out.append(b(Vector3(x - step * 1.5, y - .85, z + s * width * .42), Vector3(step * 4.5, .16, .16), DARK, 0, 0, .75 if (i / 4) % 2 else -.75))
						out.append(b(Vector3(x - step * 1.5, y - 1.5, z + s * width * .42), Vector3(step * 4.1, .18, .18), DARK))
	if f >= 1.0:
		return out
	return out.slice(0, int(out.size() * f))


func _deck_solid(root: Node3D, d: Dictionary, upto: float) -> void:
	var width: float = [2.0, 3.0, 5.0][int(d.get("width", 1))]
	var step := 2.0
	var count := int((BANK_E - BANK_W + 4.0) / step * clampf(upto, 0, 1))
	for i in count:
		var x := BANK_E + 2.0 - (i + .5) * step
		var y := deck_y(x, d)
		var roll := atan2(deck_y(x + 1, d) - deck_y(x - 1, d), 2.0)
		solid(root, Vector3(x, y - .13, BRIDGE_Z), Vector3(step * 1.08 / cos(roll), .4, width), roll)
		for s in [-1, 1]:
			solid(root, Vector3(x, y + .7, BRIDGE_Z + s * width * .5), Vector3(step * 1.05, 1.3, .16), roll)


func _bridge_nav(open: bool) -> void:
	if Game.nav == null: return
	for i in range(0, 34):
		var c: Vector2i = Game.nav.cell_of(Vector3(BANK_E + 4 - i * 2.0, 0, BRIDGE_Z))
		if c.x < 0: continue
		var was: int = Game.nav.nav_data[c.y * Game.nav.size + c.x]
		if open and was == 0:
			Game.nav.nav_data[c.y * Game.nav.size + c.x] = 1
			Game.nav._astar.set_point_solid(c, false)
			set_meta("nav_%d_%d" % [c.x, c.y], true)
		elif not open and has_meta("nav_%d_%d" % [c.x, c.y]):
			Game.nav.nav_data[c.y * Game.nav.size + c.x] = 0
			Game.nav._astar.set_point_solid(c, true)
			remove_meta("nav_%d_%d" % [c.x, c.y])


func _old_piles(root: Node3D) -> void:
	var list := []
	for i in 7:
		var x := BANK_E - 9.0 - i * 6.4
		for s in [-1, 1]:
			list.append(b(Vector3(x, -2.0, BRIDGE_Z - 7 + s * 1.1), Vector3(.42, 3.4 + fposmod(i * .7, 1.2), .42), Color("3a2a20"), 0, .22, .06 * s))
	for i in 6:
		list.append(b(Vector3(-171 + (i % 3) * .9, 1.6 + (i / 3) * .5, 51.5), Vector3(.8, .5, .9), STONE.darkened(.15), .2 * i))
	boxes(root, list)


## Trees and rocks on the line of the crossing and its approach.
func _clear_path() -> void:
	for i in Game.world._prop_items.size():
		var it: Array = Game.world._prop_items[i]
		var x := float(it[1])
		var z := float(it[3])
		if (x > -262 and x < -90 and absf(z - lerpf(60, 92, clampf((x + 150) / 55, 0, 1))) < 5.5) or (x > -262 and x < -226 and absf(z - 62) < 20):
			Game.world.set_prop_hidden(i, true)
			var c: Vector2i = Game.nav.cell_of(Vector3(x, 0, z)) if Game.nav else Vector2i.ZERO
			if Game.nav and Game.height_at(x, z) > 0.5:
				for dx in [-1, 0, 1]:
					for dz in [-1, 0, 1]:
						var cc := c + Vector2i(dx, dz)
						Game.nav.nav_data[cc.y * Game.nav.size + cc.x] = 1
						Game.nav._astar.set_point_solid(cc, false)


# --- fixed scenery ----------------------------------------------------------------------

func _well(at: Vector3) -> void:
	var well := preload("res://assets/models/village/well.glb").instantiate()
	add_child(well)
	well.position = at
	well.name = "ChapelWell"


func _farside() -> void:
	var root := Node3D.new()
	root.name = "Farside"
	add_child(root)
	var walls := []
	var roofs := []
	for h in [[-252, 52, 7.0, 6.0], [-256, 72, 8.0, 5.5]]:
		var y: float = Game.height_at(h[0], h[1])
		walls.append(b(Vector3(h[0], y + 1.3, h[1]), Vector3(h[2], 3.0, h[3]), LIME.darkened(.12)))
		for sx in [-1, 1]:
			for sz in [-1, 1]:
				walls.append(b(Vector3(h[0] + sx * h[2] * .5, y + 1.3, h[1] + sz * h[3] * .5), Vector3(.3, 3.1, .3), DARK))
		walls.append(b(Vector3(h[0] + h[2] * .5 + .03, y + 1.0, h[1]), Vector3(.1, 2.1, 1.2), DARK))
		walls.append(b(Vector3(h[0], y - .4, h[1]), Vector3(h[2] + .5, 1.2, h[3] + .5), STONE))
		roofs.append([Transform3D(Basis(Vector3.UP, PI / 2).scaled_local(Vector3(h[3] + 1.4, 2.6, h[2] + 1.2)), Vector3(h[0], y + 4.1, h[1])), Color("ba8843")])
		solid(root, Vector3(h[0], y + 1.3, h[1]), Vector3(h[2], 3.4, h[3]))
	# Leek rows and a rail fence.
	for r in 7:
		for i in 12:
			var x := -246.0 + i * 1.2
			var z := 70.0 + r * 1.3
			walls.append(b(Vector3(x, Game.height_at(x, z) + .16, z), Vector3(.16, .4, .16), Color("6d9a4a").lerp(Color("88ad62"), fposmod(i * .37 + r * .2, 1.0)), i))
		walls.append(b(Vector3(-239.4, Game.height_at(-239.4, 70 + r * 1.3) + .02, 70 + r * 1.3), Vector3(14.5, .1, .5), Color("5b4027")))
	for i in 9:
		var x := -248.0 + i * 2.0
		walls.append(b(Vector3(x, Game.height_at(x, 80.5) + .5, 80.5), Vector3(.14, 1.1, .14), OAK))
		walls.append(b(Vector3(x + 1, Game.height_at(x + 1, 80.5) + .8, 80.5), Vector3(2.0, .1, .08), OAK))
	boxes(root, walls)
	boxes(root, roofs, true)
	# Tobiah's drawing table and the sunken ferry's sign on the near bank.
	var near := []
	var ty := Game.height_at(-158, 55)
	near.append(b(Vector3(-158, ty + .8, 55), Vector3(2.0, .1, 1.1), OAK))
	for sx in [-1, 1]: near.append(b(Vector3(-158 + sx * .8, ty + .4, 55), Vector3(.12, .8, .9), DARK))
	near.append(b(Vector3(-158, ty + .87, 55), Vector3(1.1, .02, .7), LIME))
	var sy := Game.height_at(-162, 65)
	near.append(b(Vector3(-162, sy + 1.0, 65), Vector3(.14, 2.0, .14), DARK))
	near.append(b(Vector3(-162, sy + 1.7, 65), Vector3(.1, .6, 1.6), OAK))
	boxes(root, near)
	var sign := Label3D.new()
	sign.text = "FERRY\n(under the water, mind)"
	sign.font_size = 40
	sign.pixel_size = .006
	sign.position = Vector3(-161.92, sy + 1.7, 65)
	sign.rotation.y = PI / 2
	sign.modulate = Color("ffdd94")
	sign.visibility_range_end = 30
	root.add_child(sign)
	# The flood willow: straw caught high in the branches.
	var wy := Game.height_at(-164, 68)
	var straw := []
	for i in 9: straw.append(b(Vector3(-164 + sin(i * 2.1) * .9, wy + 2.7 + (i % 3) * .1, 68 + cos(i * 2.1) * .9), Vector3(.7, .05, .06), Color("c9b06a"), i * .9, .2))
	straw.append(b(Vector3(-164, wy + 2.0, 68), Vector3(.5, 4.2, .5), Color("4a3a2a")))
	for i in 5: straw.append(b(Vector3(-164 + sin(i * 1.3) * .8, wy + 4.2, 68 + cos(i * 1.3) * .8), Vector3(2.2, 1.2, 2.2), Color("6d8a4a").darkened(.05 * i), i))
	boxes(root, straw)


## Boards over windows and tarps on roofs. Fewer as the town mends itself.
const POOR_HOUSES := [17, 19, 22, 24, 21, 23, 31, 29, 33, 26, 71, 38, 40, 43]
var _shabby_views: Array = []

func _shabby() -> void:
	for idx in POOR_HOUSES:
		var h: Array = Game.world.meta.buildings[idx]
		var root := Node3D.new()
		root.position = Vector3(h[1], 6, h[2])
		root.rotation.y = float(h[5] if h.size() > 5 else 0) * PI / 2
		add_child(root)
		var z: float = h[4] * .5
		var x: float = h[3] * .5
		var list := []
		for s in [-1, 1]:
			var wx: float = s * (x + 1.22) * .5
			if (idx + s) % 3 != 0:
				for k in 3: list.append(b(Vector3(wx, 1.45 + k * .42, z + .36), Vector3(1.7, .2, .07), Color("6d4c30").lightened(.05 * k), 0, 0, .12 * sin(idx + k * 2.0)))
		list.append(b(Vector3(x * .5, 4.6 if h[0] != "home" or absi(int(h[1] * 13 + h[2] * 31)) % 4 else 4.4, z * .2), Vector3(.01, .01, .01), DARK))
		list.append(b(Vector3(-x * .55, .1, z + 1.1), Vector3(1.3, .22, .9), Color("5b4027"), .3))
		list.append(b(Vector3(x * .7, .5, z + .75), Vector3(.7, .9, .6), Color("6b4a2c"), .2, 0, .1))
		boxes(root, list, false, 1.0, 80)
		_shabby_views.append(root)


func _mend() -> void:
	var mended := int(state().houses)
	for i in _shabby_views.size():
		_shabby_views[i].visible = i >= mended
