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
var _shades: Array[MeshInstance3D] = []
var _water: Node3D


func _ready() -> void:
	name = "OpenTown"
	add_to_group("open_town")
	frontera = Game.world.get_node("Frontera")
	frontera.crowd = false
	_base_water = Game.world.water_level
	_water = Game.world.get_node("Water")
	_clear_path()
	_draw_track()
	_well(Vector3(30, 6, 29))
	_farside()
	_shabby()
	_bedroom()
	_hall_table()
	for at in [OpenSite.desk("floor"), OpenSite.desk("street")]: _desk(at)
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
	while _shades.size() < frontera.street_lamps.size():          # dark glass over the lamps nobody has lit
		var shade := MeshInstance3D.new()
		shade.mesh = FolkBody.mesh("box", .52, .71, .52)
		shade.material_override = FolkBody.mat("2b2a2c", .35)
		add_child(shade)
		shade.position = frontera.street_lamps[_shades.size()].position + Vector3.UP * .15
		_shades.append(shade)
	for i in frontera.street_lamps.size():
		var lit: bool = int(s.lamps) >= 10 or s.flags.has("lamp_%d" % i)
		_shades[i].visible = not lit
		frontera.street_lamps[i].omni_range = 9.5
		frontera.street_lamps[i].light_energy = 2.4
		frontera.street_lamps[i].visible = int(s.lamps) >= 10 or s.flags.has("lamp_%d" % i)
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
				var tone := Color("7f776c").lerp(Color("a09687"), fposmod(sin(row * 12.9 + c * 78.2) * 43.7, 1.0)) if surf == 1 else Color("9d9484").lerp(Color("b3a997"), fposmod(sin(row * 7.1 + c * 3.3) * 91.7, 1.0))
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
				# Stone bollards, so nobody parks on the gutters.
				list.append(b(Vector3(-48 + side * (width * .5 + .78), 6.34, 30 + i * 7.4), Vector3(.3, .68, .3), PALE.darkened(.12), PI / 4))
				list.append(b(Vector3(-48 + side * (width * .5 + .78), 6.7, 30 + i * 7.4), Vector3(.36, .08, .36), STONE, PI / 4))
	boxes(root, list, false, 1.0, 130)


func _ruts(root: Node3D, to_z := 90.0) -> void:
	var list := []
	var z := 18.0
	while z < to_z:
		var wob := sin(z * .21) * .35
		for x in [-1.7, -.1, 1.4]:
			list.append(b(Vector3(-48 + x + wob, 6.012, z), Vector3(.3, .012, 2.06), Color("1f150d"), sin(z * .5) * .05))
			for s in [-1, 1]: list.append(b(Vector3(-48 + x + wob + s * .24, 6.012, z + s * .3), Vector3(.17, .026, 1.7 + sin(z * 3.1 + x) * .3), Color("3f2c1c"), sin(z * .5) * .05 + s * .03))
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
	if w.st in ["done", "broken"] or (w.st == "building" and f > .75):
		_deck_solid(root, w.design, (f - .55) / .45 if w.st == "building" else 1.0)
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


## One smooth strip to walk on, with a rail each side, so there is no joint to
## catch a boot.
func _deck_solid(root: Node3D, d: Dictionary, upto: float) -> void:
	var width: float = [2.0, 3.0, 5.0][int(d.get("width", 1))]
	var spans := [[BANK_E + 2.5, lerpf(BANK_E + 2.5, BANK_W - 2.5, clampf(upto, 0, 1))]]
	if state().works.bridge.st == "broken":
		var mid := (BANK_E + BANK_W) * .5
		spans = [[BANK_E + 2.5, mid + 13.0], [mid - 13.0, BANK_W - 2.5]]
	var faces := PackedVector3Array()
	for sp in spans:
		var n := ceili(absf(sp[1] - sp[0]))
		for i in n:
			var x0 := lerpf(sp[0], sp[1], i / float(n))
			var x1 := lerpf(sp[0], sp[1], (i + 1) / float(n))
			var y0 := deck_y(x0, d) + .07
			var y1 := deck_y(x1, d) + .07
			var hw := width * .5
			_quad(faces, Vector3(x0, y0, BRIDGE_Z - hw), Vector3(x1, y1, BRIDGE_Z - hw), Vector3(x1, y1, BRIDGE_Z + hw), Vector3(x0, y0, BRIDGE_Z + hw))
			for s in [-1, 1]:
				var z: float = BRIDGE_Z + s * hw
				_quad(faces, Vector3(x0, y0 - .2, z), Vector3(x1, y1 - .2, z), Vector3(x1, y1 + 1.2, z), Vector3(x0, y0 + 1.2, z))
	var body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(faces)
	col.shape = shape
	body.add_child(col)
	root.add_child(body)


static func _quad(faces: PackedVector3Array, a: Vector3, c: Vector3, e: Vector3, g: Vector3) -> void:
	for v in [a, c, e, a, e, g]: faces.append(v)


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
## The carters' track from the south gate to the river, and on through Farside.
const TRACK := [Vector2(-48, 93), Vector2(-54, 98), Vector2(-74, 97), Vector2(-95, 93), Vector2(-114, 84), Vector2(-130, 72), Vector2(-146, 62), Vector2(-163, 60)]
const FAR_TRACK := [Vector2(-226, 60), Vector2(-236, 61), Vector2(-246, 62), Vector2(-251, 60)]


static func track_distance(p: Vector2) -> float:
	var best := INF
	for line in [TRACK, FAR_TRACK]:
		for i in line.size() - 1:
			best = minf(best, Geometry2D.get_closest_point_to_segment(p, line[i], line[i + 1]).distance_to(p))
	return best


func _clear_path() -> void:
	for i in Game.world._prop_items.size():
		var it: Array = Game.world._prop_items[i]
		var x := float(it[1])
		var z := float(it[3])
		if x < -268 or x > -40 or z < 38 or z > 112: continue
		if track_distance(Vector2(x, z)) < 5.0 or (x > -262 and x < -226 and absf(z - 62) < 20) or (x > -172 and x < -152 and absf(z - 60) < 13) or (x > -230 and x < -160 and absf(z - 60) < 7):
			Game.world.set_prop_hidden(i, true)
	_door_leaves()
	if Game.nav == null: return
	for line in [TRACK, FAR_TRACK]:
		for i in line.size() - 1:
			var n := int((line[i] as Vector2).distance_to(line[i + 1]))
			for k in n + 1:
				var q: Vector2 = (line[i] as Vector2).lerp(line[i + 1], k / float(maxi(n, 1)))
				for dx in [-2, 0, 2]:
					for dz in [-2, 0, 2]: _open_cell(q.x + dx, q.y + dz)
	for x in range(-262, -226, 2):
		for z in range(46, 82, 2):
			if Game.height_at(x, z) > .8: _open_cell(x, z)
	for x in range(-170, -152, 2):
		for z in range(48, 74, 2):
			if Game.height_at(x, z) > 1.5: _open_cell(x, z)
	for z in [84, 86, 88, 90, 92]:        # the gate towers are a hand wider than the grid thinks
		for x in [-52, -44]: _shut_cell(x, z)
	for x in [-88, -86, -84, -82, -80]:
		for z in [-32, -30, -28, -26, -18, -16, -14, -12]: _shut_cell(x, z)
	# Stalls, wells and the odd walls on the green: the baked grid doesn't know them.
	var things := [Rect2(-57, 30, 2, 2), Rect2(-26.2, 35, 4.4, 3.4), Rect2(3, 33, 10, 1), Rect2(29.4, 28.4, 1.2, 1.2)]
	for side in [-1, 1]:
		for i in 4:
			if not (i == 1 and side == 1): things.append(Rect2(-48 + side * 8 - 1.7, (17 + i * 6 if i < 2 else 47 + (i - 2) * 18) - .6, 3.4, 1.2))
	for r: Rect2 in things:
		var g := r.grow(.7)
		for x in range(int(floor(g.position.x / 2.0)) * 2, int(ceil(g.end.x / 2.0)) * 2 + 1, 2):
			for z in range(int(floor(g.position.y / 2.0)) * 2, int(ceil(g.end.y / 2.0)) * 2 + 1, 2):
				if g.has_point(Vector2(x, z)): _shut_cell(x, z)


## Open doors stop the camera instead of filling the view. People still pass:
## the leaves are on a layer that only the camera looks at.
func _door_leaves() -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 128
	body.collision_mask = 0
	add_child(body)
	var shape := BoxShape3D.new()
	shape.size = Vector3(.12, 2.66, 1.8)
	var list: Array = Game.world.meta.buildings
	for i in list.size():
		var h: Array = list[i]
		if h[0] in ["hut", "lodge"]: continue
		var door := 2.25 if h[0] == "manor" else 1.75 if h[0] == "pub" else 1.22
		var frame := Transform3D(Basis(Vector3.UP, float(h[5] if h.size() > 5 else 0) * PI / 2), Vector3(h[1], Game.height_at(h[1], h[2]), h[2]))
		for s in [-1, 1]:
			var col := CollisionShape3D.new()
			col.shape = shape
			body.add_child(col)
			col.transform = frame * Transform3D(Basis.IDENTITY, Vector3(s * (door - .1), 1.34, h[4] * .5 - 1.11))


func _open_cell(x: float, z: float) -> void:
	var c: Vector2i = Game.nav.cell_of(Vector3(x, 0, z))
	Game.nav.nav_data[c.y * Game.nav.size + c.x] = 1
	Game.nav._astar.set_point_solid(c, false)
	Game.nav._astar.set_point_weight_scale(c, 1.0)


func _shut_cell(x: float, z: float) -> void:
	var c: Vector2i = Game.nav.cell_of(Vector3(x, 0, z))
	Game.nav.nav_data[c.y * Game.nav.size + c.x] = 0
	Game.nav._astar.set_point_solid(c, true)


## Two wheel ruts and a strip of grass, so the way to the river reads as a way.
func _draw_track() -> void:
	var root := Node3D.new()
	root.name = "Track"
	add_child(root)
	var list := []
	for line in [TRACK, FAR_TRACK]:
		var last := Vector2.INF
		for i in line.size() - 1:
			var a: Vector2 = line[i]
			var c: Vector2 = line[i + 1]
			var n := ceili(a.distance_to(c) / 1.5)
			for k in n:
				var p := a.lerp(c, k / float(n))
				if last == Vector2.INF: last = p - (c - a).normalized()
				var dir := (p - last).normalized() if p != last else (c - a).normalized()
				last = p
				var side := Vector2(-dir.y, dir.x)
				var yaw := atan2(dir.x, dir.y)
				var rise := Game.height_at(p.x + dir.x * .75, p.y + dir.y * .75) - Game.height_at(p.x - dir.x * .75, p.y - dir.y * .75)
				for s in [-1, 0, 1]:
					var q: Vector2 = p + side * .82 * s
					var y := Game.height_at(q.x, q.y)
					list.append(b(Vector3(q.x, y + (.02 if s else .0), q.y), Vector3(.5 if s else 1.3, .05, 1.62), Color("5b4430").lerp(Color("6f553a"), fposmod(k * .37, 1.0)) if s else Color("84693f"), yaw, -atan2(rise, 1.5)))
	# A fingerpost outside the gate.
	var py := Game.height_at(-54.5, 94.2)
	list.append(b(Vector3(-54.5, py + 1.2, 94.2), Vector3(.14, 2.5, .14), DARK))
	list.append(b(Vector3(-55.2, py + 2.1, 94.2), Vector3(1.5, .34, .07), OAK))
	list.append(b(Vector3(-54.3, py + 1.65, 94.6), Vector3(.07, .34, 1.3), OAK, .3))
	boxes(root, list, false, 1.0, 170)
	for row in [["FERRY  600 paces", Vector3(-55.2, py + 2.1, 94.25), 0.0], ["PINEWOOD", Vector3(-54.24, py + 1.65, 94.62), PI / 2 + .3]]:
		var l := Label3D.new()
		l.text = row[0]
		l.font_size = 40
		l.pixel_size = .0036
		l.position = row[1]
		l.rotation.y = row[2]
		l.modulate = Color("f3e3bd")
		l.visibility_range_end = 26
		root.add_child(l)


# --- fixed scenery ----------------------------------------------------------------------

func _well(at: Vector3) -> void:
	var well := preload("res://assets/models/village/well.glb").instantiate()
	add_child(well)
	well.position = at
	well.name = "ChapelWell"


## A paper tag on a string: the lenders have been round.
func _tag(root: Node3D, at: Vector3, number: String, yaw := 0.0) -> void:
	var l := Label3D.new()
	l.text = "PELL & DAUGHTERS\nITEM " + number
	l.font_size = 40
	l.pixel_size = .0012
	l.outline_size = 0
	l.modulate = Color("5b2a22")
	l.position = at
	l.rotation.y = yaw
	l.visibility_range_end = 9
	root.add_child(l)
	var back := Vector3(sin(yaw), 0, cos(yaw)) * -.012
	boxes(root, [b(at + back, Vector3(.42, .15, .008), Color("f0e2bd"), yaw), b(at + back + Vector3(0, .13, 0), Vector3(.008, .12, .008), Color("8a6a4a"), yaw)], false, 1.0, 14)


## Lloyd's room: what a man owns the morning it is carried off.
func _bedroom() -> void:
	var root := Node3D.new()
	root.name = "Bedroom"
	add_child(root)
	var f := 9.6
	var l := []
	# Pale patches where a rug and three paintings used to be.
	l.append(b(Vector3(8.6, f + .012, -93.0), Vector3(3.4, .01, 4.6), Color("a5683f")))
	for i in 2: l.append(b(Vector3(4.6 + i * 5.4, f + 1.75, -85.2), Vector3([.9, .8][i], [1.1, 1.0][i], .02), Color("d9ccb8")))
	# Standing mirror.
	var m := Vector3(5.75, f, -97.2)
	l.append(b(m + Vector3(0, 1.0, 0), Vector3(.09, 1.8, .92), DARK, 0, 0, .07))
	l.append(b(m + Vector3(.05, 1.02, 0), Vector3(.04, 1.6, .74), Color("9fb9c4"), 0, 0, .07))
	l.append(b(m + Vector3(.075, 1.35, .1), Vector3(.012, .5, .02), Color("5f7480"), 0, .7, .07))
	for sz in [-1, 1]: l.append(b(m + Vector3(0, .06, sz * .4), Vector3(.6, .1, .08), DARK))
	# Desk under a drift of unopened letters.
	var d := Vector3(12.75, f, -94.4)
	l.append(b(d + Vector3(0, .76, 0), Vector3(.8, .07, 1.5), OAK))
	for sx in [-1, 1]:
		for sz in [-1, 1]: l.append(b(d + Vector3(sx * .32, .37, sz * .66), Vector3(.08, .74, .08), DARK))
	for i in 41:
		var a := fposmod(i * .618, 1.0)
		var c := fposmod(i * .377, 1.0)
		var on: bool = i < 30
		l.append(b(d + (Vector3(a * .62 - .31, .8 + (i % 7) * .017, c * 1.2 - .6) if on else Vector3(-.7 + a * .5, .015 + i * .0005, c * 1.7 - .85)), Vector3(.2, .014, .13), Color("f2e6c8").darkened(.07 * (i % 3)), i * 1.3))
		if i % 2 == 0: l.append(b(d + (Vector3(a * .62 - .31, .809 + (i % 7) * .017, c * 1.2 - .6) if on else Vector3(-.7 + a * .5, .025, c * 1.7 - .85)), Vector3(.03, .012, .03), Color("a03328"), i * 1.3))
	l.append(b(d + Vector3(-.85, .45, 0), Vector3(.5, .06, .5), OAK))
	l.append(b(d + Vector3(-1.08, .8, 0), Vector3(.06, .7, .5), DARK))
	for sz in [-1, 1]: l.append(b(d + Vector3(-.85, .22, sz * .2), Vector3(.46, .44, .06), DARK))
	# Wardrobe, one door open, nine coats.
	var w := Vector3(2.65, f, -89.6)
	l.append(b(w + Vector3(-.27, 1.15, 0), Vector3(.08, 2.3, 1.9), OAK.darkened(.3)))
	for sz in [-1, 1]: l.append(b(w + Vector3(.05, 1.15, sz * .95), Vector3(.7, 2.3, .07), OAK))
	for y in [.08, 2.28]: l.append(b(w + Vector3(.05, y, 0), Vector3(.8, .1, 2.05), DARK))
	l.append(b(w + Vector3(.42, 1.15, -.48), Vector3(.05, 2.1, .92), OAK))
	l.append(b(w + Vector3(.8, 1.15, 1.02), Vector3(.8, 2.1, .05), OAK, -.25))
	l.append(b(w + Vector3(.05, 2.02, 0), Vector3(.04, .04, 1.8), Color("b3914e")))
	for i in 9: l.append(b(w + Vector3(.05, 1.42 - (i % 3) * .05, -.78 + i * .19), Vector3(.46, 1.1 + (i % 3) * .1, .13), [Color("7a2e3a"), Color("2f4a62"), Color("8a6a2a"), Color("4d3a5e"), Color("2f5a4a")][i % 5]))
	# The window over the town.
	var v := Vector3(7.2, f + 1.65, -85.22)
	l.append(b(v, Vector3(1.9, 1.7, .06), DARK))
	for sx in [-1, 1]:
		l.append(b(v + Vector3(sx * 1.05, .02, -.08), Vector3(.34, 1.95, .1), Color("7a2e3a")))
		l.append(b(v + Vector3(sx * .47, 0, -.04), Vector3(.05, 1.6, .05), DARK))
	l.append(b(v + Vector3(0, 1.02, -.1), Vector3(2.6, .06, .06), Color("b3914e")))
	l.append(b(v + Vector3(0, 0, -.045), Vector3(1.8, .05, .05), DARK))
	# Boots, dated by their mud.
	for i in 2:
		var at := Vector3(7.9 + i * .22, f, -99.5 + i * .1)
		l.append(b(at + Vector3(0, .24, 0), Vector3(.13, .44, .15), Color("3a2a20"), .3 * i))
		l.append(b(at + Vector3(0, .07, .09), Vector3(.14, .14, .3), Color("6b5138"), .3 * i))
		l.append(b(at + Vector3(0, .17, 0), Vector3(.145, .12, .165), Color("7d6245"), .3 * i))
	# Packed already.
	for i in 5: l.append(b(Vector3(12.6 - (i % 3) * .75, f + .28 + (i / 3) * .56, -90.4 + (i % 2) * .15), Vector3(.7, .54, .6), Color("8a6a42").darkened(.06 * i), .1 * i))
	l.append(b(Vector3(9.6, f + .15, -90.2), Vector3(.3, .3, 2.6), Color("7a2e3a"), PI / 2 + .12))
	boxes(root, l, false, 1.0, 60)
	var glass := boxes(root, [b(v + Vector3(0, 0, -.034), Vector3(1.78, 1.56, .02), Color("cfe3ee")), b(v + Vector3(0, -.42, -.038), Vector3(1.78, .7, .02), Color("93a07c")), b(v + Vector3(-.35, -.3, -.041), Vector3(.5, .3, .02), Color("a5634a")), b(v + Vector3(.4, -.36, -.041), Vector3(.6, .24, .02), Color("8a5038"))], false, 1.0, 60)
	(glass.multimesh.mesh as BoxMesh).material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var sun := OmniLight3D.new()
	sun.position = Vector3(7.2, f + 1.8, -87.2)
	sun.light_color = Color("dfeaf2")
	sun.light_energy = 1.5
	sun.omni_range = 9
	sun.distance_fade_enabled = true
	sun.distance_fade_begin = 28
	root.add_child(sun)
	_tag(root, m + Vector3(.13, 1.75, .28), "22", PI / 2)
	_tag(root, w + Vector3(.46, 1.5, -.5), "20", PI / 2)
	_tag(root, Vector3(10, f + 1.0, -97.72), "19", 0.0)
	_tag(root, d + Vector3(-.41, .6, .4), "21", -PI / 2)
	_tag(root, Vector3(12.2, f + .4, -90.02), "14 TO 18", 0.0)


## Miss Pell's travelling desk, set up in the middle of someone else's hall.
func _hall_table() -> void:
	var root := Node3D.new()
	add_child(root)
	var at := Vector3(23.4, 6, -96.6)
	var l := [b(at + Vector3(0, .78, 0), Vector3(1.3, .06, .8), DARK), b(at + Vector3(.1, .83, .05), Vector3(.5, .05, .36), Color("26303c")), b(at + Vector3(.1, .86, .05), Vector3(.46, .02, .32), Color("f0e2bd"))]
	for sx in [-1, 1]: l.append(b(at + Vector3(sx * .55, .38, 0), Vector3(.06, .8, .66), DARK, 0, .3 * sx))
	for i in 8: l.append(b(at + Vector3(-.4 + (i % 4) * .06, .83 + (i / 4) * .02, .2 - (i / 4) * .12), Vector3(.05, .02 + (i % 3) * .02, .05), Color("d5d9de")))
	# What has already come downstairs.
	for i in 7: l.append(b(Vector3(29.5 + (i % 3) * .95, 6.35 + (i / 3) * .68, -89.4 + (i % 2) * .5), Vector3(.86, .66, .8), Color("8a6a42").darkened(.05 * i), .12 * i))
	l.append(b(Vector3(28.4, 6.6, -91.4), Vector3(.12, 1.2, 1.5), Color("b3914e"), .2, 0, .25))
	l.append(b(Vector3(28.46, 6.62, -91.4), Vector3(.12, 1.0, 1.3), Color("4d5f52"), .2, 0, .25))
	boxes(root, l, false, 1.0, 60)
	_tag(root, Vector3(29.9, 6.5, -88.86), "1 TO 13", 0.0)


## A sloping drawing table with a sheet pinned to it.
func _desk(at: Vector3) -> void:
	var root := Node3D.new()
	root.position = at
	add_child(root)
	var l := [b(Vector3(0, .95, 0), Vector3(1.35, .05, .85), OAK, 0, .32), b(Vector3(0, .985, .01), Vector3(1.0, .02, .66), Color("f2e8cc"), 0, .32),
		b(Vector3(.1, 1.0, .02), Vector3(.6, .012, .02), Color("4a6a86"), .3, .32), b(Vector3(-.2, 1.0, .1), Vector3(.02, .012, .34), Color("4a6a86"), .1, .32), b(Vector3(.56, .92, .3), Vector3(.14, .16, .14), Color("9a5d3a"))]
	for sx in [-1, 1]:
		l.append(b(Vector3(sx * .55, .46, .16), Vector3(.07, .92, .07), DARK, 0, .1))
		l.append(b(Vector3(sx * .55, .52, -.22), Vector3(.07, 1.06, .07), DARK, 0, -.1))
	l.append(b(Vector3(0, .3, -.02), Vector3(1.1, .06, .06), DARK))
	boxes(root, l, false, 1.0, 70)
	solid(root, Vector3(0, .22, 0), Vector3(1.3, .44, .7))   # low, so it never hides its own prompt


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
	sign.pixel_size = .0036
	sign.position = Vector3(-161.92, sy + 1.7, 65)
	sign.rotation.y = PI / 2
	sign.modulate = Color("ffdd94")
	sign.visibility_range_end = 30
	root.add_child(sign)
	# The flood willow: straw caught high in the branches.
	var wy := Game.height_at(-164, 68)
	var straw := []
	for i in 9: straw.append(b(Vector3(-164 + sin(i * 2.1) * .9, wy + 2.7 + (i % 3) * .1, 68 + cos(i * 2.1) * .9), Vector3(.7, .05, .06), Color("c9b06a"), i * .9, .2))
	var tree: Node3D = load("res://assets/models/nature/CommonTree_3.gltf").instantiate()
	tree.scale = Vector3.ONE * .8
	root.add_child(tree)
	tree.position = Vector3(-164, wy - .1, 68)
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
